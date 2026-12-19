N6R1CW – Podok helyreállása
A kiírás 7.3. pontjának kérdései

1. Mire való a Deployment?
Megadom benne, hogy milyen konténert szeretnék futtatni és hány példányban.
Frissítéskor a Deployment vezérli, hogy az új példányok hogyan vegyék át
a régiek helyét.

2. Mire való a ReplicaSet?
Figyeli, hogy megvan-e a kért számú Pod. Ha például kettőből törlök egyet,
újat indít helyette. Az új Pod más nevet kap.

3. Mire való a Service?
Akkor is ugyanazon a néven lehet elérni az alkalmazást, ha egy Pod kicserélődik.
Az Nginx és a terhelésgenerátor a python-backend nevet és a 18473-as portot
használja. A Service az üzemkész backendekhez irányítja a kapcsolatokat.

4. Miért működik újra az alkalmazás, ha törlök egy Podot?
A törléssel a kívánt példányszám megmarad, így a ReplicaSet pótolja a Podot.
A Python esetén a másik példány mind az öt próbakérésre válaszolt. Az Nginxből
csak egy volt, ezért ott rövid kiesést tapasztaltam. A törlés után 13 másodperccel
már újra megkaptam a weboldalt.

5. Mi történik ilyenkor a HPA-val?
A Pod törlése önmagában nem változtatja meg a kívánt példányszámot. A kész
Podok száma átmenetileg csökkenhet. A HPA továbbra is a CPU-terhelés alapján
állítja a kívánt értéket 2 és 5 között. Nálam a pótlás után ismét két kész
backend volt, a HPA 8%-ot mutatott az 50%-os cél mellett.

A parancsok eredménye az evidence/recovery.txt fájlban olvasható.
