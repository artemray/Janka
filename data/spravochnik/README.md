# Справочник населённых мест (OpenStreetMap)

`osm-mesta.tsv` — населённые пункты Беларуси из OpenStreetMap (узлы `place=city|town|village|hamlet|isolated_dwelling|locality|suburb|neighbourhood|farm`): координаты, названия (`name`, `name:be`, `name:ru`, `name:pl`, `name:be-tarask`, старые и другие названия), район и область. Выгрузка 28.11.2026 через Overpass API.

На карте сайта не показывается. Нужен при сборке: подставить координаты и белорусские названия мест из документов.

Данные © участники OpenStreetMap, лицензия ODbL 1.0 — https://www.openstreetmap.org/copyright

`be-nazvy-ruchnye.json` — белорусские названия мест, проверенные вручную (русское → белорусское), для мест, которых нет в OpenStreetMap или где OSM даёт нынешнее имя. Правило: не больше одной «о/ё» в слове (аканне), яканне, -ье → -е.
