var map = L.map('map').setView([37.8, -96], 4);

var tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'
}).addTo(map);

async function displayCornMap() {
    const response = await fetch("static/media/corn_map.geojson");
    const data = await response.json();
    L.geoJson(data, {
        style: {
            color: "#ffffff",
        }
    }).addTo(map);
}

displayCornMap();