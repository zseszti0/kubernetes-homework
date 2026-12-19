# A webapp telepítése Helmmel

A chart neve `n6r1cwHW`, a release neve `webapp`, a névtér `n6r1cw`. A parancsokat a projekt gyökeréből, Bash alatt kell futtatni. A névtérben a kézi változatot előbb el kell távolítani a [fő leírás](../../README.md) szerint. A NodePortnak szabadnak kell lennie.

## Telepítés

```bash
chmod +x deploy.sh
helm lint ./helm/webapp
helm template webapp ./helm/webapp -n n6r1cw
./deploy.sh
helm list -n n6r1cw
helm status webapp -n n6r1cw
helm get values webapp -n n6r1cw --all
kubectl get deploy,svc,cm,hpa -n n6r1cw
```

A szkript a `settings.sh` fájlból olvassa a névteret. A chart három Deploymentet, két Service-t, két ConfigMapet és egy HPA-t hoz létre. A [helyi ellenőrzés](../../evidence/helm-lint.txt) sikerült.

## Beállítások és frissítés

A [values.yaml](values.yaml) a mérés végén használt beállításokat tartalmazza.

| Mező | Mire használom? |
|---|---|
| `python.image.repository` és `python.image.tag` | Mindkét Python-konténer image-e. A beadott verzió 2.0. |
| `python.servicePort` | A belső Service portja. Az Nginx és a generátor is innen kapja. |
| `nginx.image` és `nginx.service.nodePort` | Az Nginx image-e és a külső port. |
| `replicas` és `resources` | Mindhárom komponens saját példányszáma, CPU- és memóriaértékei. A backendnél a HPA kezeli a további skálázást. |
| `hpa` | Minimum 2, maximum 5 Pod, 50%-os CPU-cél. |
| `loadGenerator.config` | A szünet, a számítás hossza és a párhuzamos kérések száma. |

Az első telepítésnél a `requestInterval` értéke 1 volt. Ez látszik a [mentett YAML-ban](../../evidence/rendered.yaml). A frissítés után 12 lett. A kísérlet megismétléséhez az első telepítés előtt állítsd 1-re, majd írd vissza 12-re és futtasd újra a szkriptet.

```bash
./deploy.sh
helm history webapp -n n6r1cw
kubectl -n n6r1cw exec deployment/python-load-generator -- printenv REQUEST_INTERVAL
kubectl -n n6r1cw logs deployment/python-load-generator --tail=6
```

A futó Podban 12-nek kell megjelennie. A ConfigMap változásakor a Pod sablonjában lévő ellenőrző összeg is változik, így a módosított beállítást új Pod kapja meg. Az Nginx fájljai a [files](files/) mappában vannak.

## Eltávolítás és újratelepítés

```bash
helm uninstall webapp -n n6r1cw --wait
helm list -n n6r1cw
kubectl get namespace n6r1cw
```

A névtér megmarad. Az alkalmazást újra a `./deploy.sh` paranccsal lehet telepíteni. Az API ellenőrzéséhez a klasztert elérő gépen futtasd a következőket.

```bash
source ./session.sh
curl -fsS --max-time 10 "$BASE/health"
curl -fsS --max-time 10 "$BASE/api/message"
```

Az újratelepítési próbán az Nginx 504-es hibát adott. A belső Service az Nginx Podból már válaszolt. A `hazi rollout restart deployment/nginx-frontend` és a `hazi rollout status deployment/nginx-frontend` után mindkét kérés sikerült. [A mérés vége](../../screenshots/38.png)
