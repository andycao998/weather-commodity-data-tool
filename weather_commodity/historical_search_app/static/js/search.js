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

L.marker([41.73727, -87.77734]).addTo(map).bindPopup("CHICAGO MIDWAY AIRPORT 3 SW, IL US<br>41.73727°, -87.77734°")
L.marker([41.01805, -91.95463]).addTo(map).bindPopup("FAIRFIELD, IA US<br>41.01805°, -91.95463°")