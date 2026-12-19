# Kubernetes házi – Nginx és Python

**N6R1CW** · A névtér neve `n6r1cw` · [Egyoldalas összefoglaló](N6R1CW-dokumentacio.pdf)

## 1. Mit csinál az alkalmazás?

A weboldalon három gomb van. Az elsővel üzenetet kérek a Pythontól, a másodikkal megnézem, melyik Pod válaszolt, a harmadikkal két másodpercig prímszámokat számoltatok. Külön Podból is küldtem számítási feladatokat, hogy lássam, mikor indít a Kubernetes több példányt.

A `/api/message` adja az üzenetet, a `/api/info` a gépnevet és a verziót. A `/api/compute` alapból 1 másodpercig számol, a `seconds` paraméterrel legfeljebb 15 másodpercig. Visszaadja a talált prímek számát, a futásidőt és a Pod nevét. A `/health` végpontot a Kubernetes is használja annak ellenőrzésére, hogy a backend működik-e és fogadhat-e kéréseket.

![A böngészőben az Üzenet gomb megnyomása után megjelent a Python válasza](screenshots/2.png)

## 2. Felépítés

```mermaid
flowchart TD
    A["Böngésző"] --> B["nginx-frontend Service · NodePort 31573"]
    B --> C["Nginx Pod · 80"]
    C -->|API és health| D["python-backend Service · ClusterIP 18473"]
    E["Terhelésgenerátor"] -->|/api/compute| D
    D --> F["Python Podok · 5000"]
    G["HPA · CPU-cél 50%"] -->|2–5 példány| H["python-backend Deployment"]
    H --> I["ReplicaSet"]
    I --> F
```

Az Nginx adja a HTML-oldalt. Az API-kéréseket a `http://python-backend:18473` címre továbbítja. A terhelésgenerátor közvetlenül ugyanezt a Service-t hívja. Így a Podok cseréjénél nem kell átírni az IP-címeket.

A böngészős képeken azért látszik a `127.0.0.1:8080` cím, mert a saját gépemről SSH-alagúton át értem el a NodePortot. A klaszteren a külső port `31573` volt.

## 3. Docker image készítése

A backend és a terhelésgenerátor ugyanazt az image-et használja. Az `APP_MODE=server` elindítja a Flask alkalmazást Gunicornnal. Az `APP_MODE=load-generator` a kéréseket küldő programot indítja el. Az Nginxhez a hivatalos `nginx:stable-alpine` image-et használtam.

A [Dockerfile](python-app/Dockerfile) Python 3.12-re épül. A projekt gyökeréből így készíthető el mindkét változat. A `set-version.py` az üzenetet és a verziószámot írja át az `app.py` fájlban. A második futtatás után újra a beadott 2.0-s kód marad meg.

```bash
source ./settings.sh
python3 python-app/set-version.py 1.0
docker build -t "$REPO:1.0" ./python-app
python3 python-app/set-version.py 2.0
docker build -t "$REPO:2.0" ./python-app
```

A feltöltéshez a célrepóhoz írási jog kell. A méréseknél a `shilika/python-homework` repót használtam.

```bash
docker login
docker push "$REPO:1.0"
docker push "$REPO:2.0"
```

## 4. Kézi telepítés Kubernetesre

A parancsokat Bash alatt, a projekt gyökeréből futtattam. A `settings.sh` már tartalmazza a névteret és a portokat. A `configure.py` az első beállításhoz kellett. A beadott példány már be van állítva.

A kézi és a Helm-telepítés azonos neveket használ. Ugyanabban a névtérben egyszerre csak az egyik fusson. Aki rögtön Helmmel telepít, a 9. ponttal kezdhet.

```bash
chmod +x deploy.sh load.sh measure.sh
source ./session.sh
kubectl get namespace "$NS"
```

Ha a névtér még nem létezik (`NotFound`), a `kubectl create namespace "$NS"` paranccsal lehet létrehozni. A `hazi` rövidítés a `kubectl -n "$NS"` parancsot futtatja. A `BASE` egy node belső címét és a NodePortot tartalmazza, ezért a próbakéréseket a klasztert elérő gépről küldtem.

```bash
hazi apply --dry-run=server -f k8s/
hazi apply -f k8s/python-service.yaml -f k8s/python-deployment.yaml
hazi rollout status deployment/python-backend
hazi apply -f k8s/nginx-configmap.yaml -f k8s/nginx-service.yaml -f k8s/nginx-deployment.yaml
hazi rollout status deployment/nginx-frontend
hazi apply -f k8s/load-generator-configmap.yaml
hazi patch cm load-generator-config --type merge -p '{"data":{"REQUEST_INTERVAL":"20","COMPUTE_DURATION":"0.1","CONCURRENT_REQUESTS":"1"}}'
hazi apply -f k8s/load-generator-deployment.yaml -f k8s/python-hpa.yaml
hazi get all
curl -fsS "$BASE/health"
curl -fsS "$BASE/api/info"
```

Az első mérés előtt kis terhelésre állítottam a generátort. A kiinduló tesztben a Python 1.0 és a HTML V1 futott. A mentett YAML-ok már a frissítés utáni Python 2.0-t és HTML V2-t telepítik.

## 5. Terhelésgenerálás

A `load-generator-config` ConfigMapben a `BACKEND_URL` adja meg a Service címét. A `COMPUTE_DURATION` egy számítás hossza, a `CONCURRENT_REQUESTS` az egyszerre küldött kérések száma. A generátor az összes válasz után még `REQUEST_INTERVAL` másodpercet vár a következő körig.

| Beállítás | Szünet | Számítás | Egyidejű kérés |
|---|---:|---:|---:|
| Eredeti ConfigMap | 1 mp | 5 mp | 3 |
| [Kis terhelés](evidence/low.txt) | 20 mp | 0,1 mp | 1 |
| [Közepes terhelés](evidence/medium.txt) | 5 mp | 1 mp | 2 |
| [Nagy terhelés](evidence/high.txt) | 1 mp | 10 mp | 10 |

A kézi telepítésnél a `./load.sh low`, `./load.sh medium` és `./load.sh high` parancsokkal lehet váltani. A szkript újraindítja a generátort, mert a környezeti változókat a Pod induláskor kapja meg. A `./measure.sh high 9` például kilenc mintát ment, a minták között 15 másodpercet vár.

A visszaskálázáshoz a `hazi scale deployment/python-load-generator --replicas=0` paranccsal leállítottam a generátort. A backend példányszámát a HPA-ra hagytam.

## 6. CPU és memória

| Komponens | CPU-kérés | CPU-korlát | Memóriakérés | Memóriakorlát |
|---|---:|---:|---:|---:|
| Python | 100m | 500m | 128Mi | 256Mi |
| Nginx | 50m | 250m | 64Mi | 128Mi |
| Terhelésgenerátor | 50m | 200m | 64Mi | 128Mi |

A kérés alapján a Kubernetes eldönti, melyik gépen fér el a Pod. Ha van szabad kapacitás, a konténer ennél többet is használhat. A CPU-korlátnál a rendszer lassítja a futást. A memóriakorlát túllépésekor leállíthatja a folyamatot (`OOMKilled`), majd a konténer újraindulhat.

A legtöbb CPU-t a Python használta, mert ott futott a prímszámítás. A [nagy terhelésű képen](screenshots/10.png) a Python Podok egyenként 420–454m CPU-t és 41 MiB memóriát használtak. Ugyanekkor az Nginx 1m, a generátor 3m CPU-t használt.

A Podok és a gépek terhelése a `kubectl top pods -n n6r1cw` és a `kubectl top nodes` parancsokkal kérdezhető le.

## 7. Automatikus skálázás

A [python-hpa](k8s/python-hpa.yaml) a backend példányszámát 2 és 5 között állítja. A cél a kért 100m CPU 50%-a, vagyis átlagosan 50m Podonként. Ezért lehetséges a képen látható 444% is. Egy Pod átlagosan körülbelül 444m CPU-t használt, ami még az 500m korlát alatt van.

| Mérési szakasz | A HPA által jelzett CPU a naplóban | Kész backendek |
|---|---:|---:|
| Kis terhelés | 1–5% | 2 |
| Közepes terhelés | 14–43% | 5 |
| Nagy terhelés | legfeljebb 453% | 5 |
| Leállítás után, a mérés végén | 1–2% | 2 |

Az eseményeket a `kubectl describe hpa python-hpa -n n6r1cw` paranccsal néztem meg. Az események szerint a példányszám **2 → 3 → 5 → 2** volt. A közepes mérés első mintájában már öt Pod futott. A nagy terhelésnél tovább nőtt a CPU-használat, de a HPA ötnél több példányt nem indított.

A [visszaskálázás mérését](evidence/down.txt) 22:28:04-kor kezdtem. A Deployment 22:33:43-kor mutatott először újra `2/2` értéket. Ez **5 perc 39 másodperc** az első mintától. A HPA a következő mintában, 22:33:58-kor jelzett két példányt. A késleltetés segít elkerülni, hogy egy rövid terheléscsökkenés után rögtön leálljanak a Podok. Az időpontok a napló szerint UTC-ben vannak.

<details>
<summary>A skálázás képei és eseményei</summary>

![Nagy terhelésnél öt Python Pod futott](screenshots/10.png)

![A HPA eseményei először három, majd öt, végül két példányt mutatnak](screenshots/13.png)

</details>

## 8. Hibatűrés és frissítések

**Python Pod törlése.** Az `m2k2m` végű Pod helyére a `gt72n` végű került. Közben mind az öt próbakérésre a `wmrtq` végű Pod válaszolt az Nginxen keresztül. Az új Pod 11 másodpercesen már üzemkész volt.

**Nginx Pod törlése.** A `gmm4c` végű Pod helyére a `pznss` végű került. Itt csak egy példány volt, így az öt próbakérés alatt nem lehetett kapcsolódni. A törléstől számítva 13 másodperc múlva már újra megkaptam a HTML-oldalt. [Mérési napló](evidence/recovery.txt) · [A helyreállás magyarázata](README.txt)

**HTML-frissítés.** A `FRONTEND V1` feliratot `FRONTEND V2`-re cseréltem, frissítettem az `nginx-config` ConfigMapet, majd újraindítottam az Nginxet. Ugyanazt az Nginx image-et használtam végig.

**Python-frissítés.** A 2.0-s image-re váltáskor az új ReplicaSet fokozatosan átvette a régitől a kéréseket. A nyolc próba közül egy 502-es hibát adott. A következő kérés már sikerült, a végén pedig az új üzenet érkezett. A generátort is átállítottam 2.0-ra. [A frissítés naplója](evidence/update.txt)

## 9. Helm

A chart neve `n6r1cwHW`, a telepítés neve `webapp`. A kiírás 10.3. pontja alapján az összes erőforrás az `n6r1cw` névtérbe kerül. A [deploy.sh](deploy.sh) ellenőrzi a Helmet, telepít vagy frissít, majd kiírja az állapotot. Ha a kézi példány még fut, először a `kubectl -n n6r1cw get -f k8s/ -o name` paranccsal ellenőrizhető a nyolc objektum. Csak a saját kézi telepítés eltávolítására használtam a `kubectl -n n6r1cw delete -f k8s/ --wait=true` parancsot.

```bash
chmod +x deploy.sh
helm lint ./helm/webapp
helm template webapp ./helm/webapp -n n6r1cw
./deploy.sh
helm list -n n6r1cw
helm status webapp -n n6r1cw
helm get values webapp -n n6r1cw --all
```

A [values.yaml](helm/webapp/values.yaml) fájlban 1-ről 12 másodpercre változtattam a `requestInterval` értékét, majd újra futtattam a `./deploy.sh` parancsot. A 2. revízió megszakadt (`context canceled`). A 3. sikerült, és a futó Podban is 12 lett az érték. A beadott fájl ezt az utolsó beállítást tartalmazza.

A `helm uninstall webapp -n n6r1cw --wait` eltávolította a release-t. A névtér megmaradt, mert a szkript a `--create-namespace` kapcsolót használja, és a chart nem tartalmaz külön Namespace objektumot.

A `./deploy.sh` újra létrehozta az alkalmazást. Eleinte két kérésre 504 érkezett. A belső Service válaszolt, majd az Nginx újraindítása után a weboldalon keresztül is működött az API. A hiba pontos okát nem sikerült igazolni. [Helm-napló](evidence/helm.txt) · [Telepítési részletek](helm/webapp/README.md)

## 10. Teszteredmények

A sorszámok a kiírás 10.1. pontját követik. A képek mellett az [eredeti terminálkimenetek](evidence/) is megvannak.

| Teszt | Eredmény | Képek és naplók |
|---|---|---|
| 1. Weboldal | Megjelent a három gomb. | [Kezdőlap](screenshots/1.png) |
| 2. Üzenet | Az API JSON-ban válaszolt. | [Üzenet](screenshots/2.png) |
| 3. Több backend | 20 kérésből 10-et az egyik, 10-et a másik Pod kapott. | [Első](screenshots/3.png) · [Második](screenshots/4.png) · [Napló](evidence/api.txt) |
| 4. Számítás | A terminálban a 2 másodperces próba 17 129 prímet talált. | [Böngészős próba](screenshots/5.png) · [Terminál](evidence/api.txt) |
| 5. Példányszám | Kezdetben két Python Pod futott. | [Kezdőállapot](screenshots/0.png) |
| 6. Erőforrások | Látszott a CPU és a memória Podonként. | [Metrikák](screenshots/6.png) |
| 7. Terhelés | A három beállítás mellett eltérő CPU-használatot mértem. | [Kis](screenshots/7.png) · [Közepes](screenshots/8.png) · [Nagy](screenshots/9.png) |
| 8. Felskálázás | A HPA háromra, majd ötre emelte a példányszámot. | [Öt Pod](screenshots/10.png) · [Események](screenshots/11.png) |
| 9. Visszaskálázás | Végül két kész példány maradt. | [Állapot](screenshots/12.png) · [Események](screenshots/13.png) |
| 10. Python törlése | Az új Pod elkészült, a másik válaszolt. | [Előtte](screenshots/14.png) · [Pótlás](screenshots/15.png) |
| 11. Nginx törlése | Rövid kiesés után visszajött az oldal. | [Előtte](screenshots/17.png) · [Közben](screenshots/18.png) · [Utána](screenshots/19.png) |
| 12. ConfigMap | Az oldal felirata megváltozott. | [V1](screenshots/1.png) · [V2](screenshots/20.png) |
| 13. Python image | Az új ReplicaSet két kész Poddal vette át a forgalmat. | [1.0](screenshots/22.png) · [Image-ek](screenshots/23.png) · [Csere](screenshots/24.png) · [2.0](screenshots/25.png) · [Ellenőrzés](screenshots/26.png) |
| 14. Helm-telepítés | Nyolc erőforrás, sikeres első telepítés. | [Sablonok](screenshots/27.png) · [Telepítés](screenshots/28.png) · [Állapot](screenshots/32.png) · [API](screenshots/33.png) |
| 15. Helm-frissítés | A generátor már 12 másodpercet várt. | [Előzmények és napló](screenshots/36.png) |
| 16. Helm-törlés | A release eltűnt, a névtér megmaradt. Az újratelepítés után az API ismét válaszolt. | [Törlés](evidence/helm.txt#L143-L150) · [Újratelepítés](screenshots/37.png) · [Végállapot](screenshots/38.png) |
