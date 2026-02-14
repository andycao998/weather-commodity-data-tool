var map = L.map('map').setView([37.8, -96], 4);

var tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'
}).addTo(map);

function style() {
    return {
        fillColor: "#0F52BA",
        weight: 2,
        opacity: 1,
        color: "#0F52BA",
        fillOpacity: 0.2
    };
}

async function displayCornMap() {
    const response = await fetch("static/media/corn_map.geojson");
    const data = await response.json();
    L.geoJson(data, {
        style: style
    }).addTo(map);
}

displayCornMap();

L.marker([41.01805, -91.95463]).addTo(map).bindPopup("FAIRFIELD, IA US<br>41.01805°, -91.95463°")
L.marker([42.7572, -95.5377]).addTo(map).bindPopup("CHEROKEE, IA US<br>42.7572°, -95.5377°")
L.marker([42.88262, -91.83025]).addTo(map).bindPopup("FAYETTE, IA US<br>42.88262°, -91.83025°")
L.marker([41.40248, -94.01466]).addTo(map).bindPopup("WINTERSET 4 N, IA US<br>41.40248°, -94.01466°")
L.marker([41.3044, -95.3844]).addTo(map).bindPopup("OAKLAND, IA US<br>41.3044°, -95.3844°")