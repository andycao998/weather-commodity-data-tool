var map = L.map('map').setView([37.8, -96], 4);

var tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
    maxZoom: 19,
    attribution: '&copy; <a href="http://www.openstreetmap.org/copyright">OpenStreetMap</a>'
}).addTo(map);

var activeLayer;

map.on('click', function(e) {
    const lat = e.latlng.lat;
    const long = e.latlng.lng;
    const marker = L.marker(e.latlng).addTo(map);

    marker.bindPopup(`${lat}°, ${long}°<br><a href="" class="data-link">Explore</a>`)
    marker.on('popupopen', function(e) {
        const popup = e.popup.getElement();
        const link = popup.querySelector(".data-link");

        const commodity = document.getElementById("commodity-input").value;

        if (commodity === "" || activeLayer === null) {
            link.text = "Please select a commodity first";
            return;
        }

        const point = turf.point([long, lat]);
        let inPolygon = false;

        activeLayer.eachLayer(function(layer) {
            const geojson = layer.toGeoJSON();
            console.log(geojson);

            if (turf.booleanPointInPolygon(point, geojson)) {
                inPolygon = true;
            }
        })

        if (inPolygon) {
            const year1 = document.getElementById("year-input").value;
            const year2 = document.getElementById("compare-year-input").value;
            const variable = document.getElementById("variable-input").value;
            const stage = document.getElementById("stage-input").value;
            const energy = document.getElementById("energy-input").value;
            let url = `/search/fetch-data/?commodity=${commodity}&year=${year1}&lat=${lat}&long=${long}&variable=${variable}&stage=${stage}&energy=${energy}`;

            if(year2 !== "")
            {
                url += `&year2=${year2}`;
            }

            link.href = url;
        }
        else {
            link.text = "Please select a location within the active region"
        }
    })
})

document.getElementById("commodity-input").addEventListener("change", function() {
    selectCommodity(this.options[this.selectedIndex].text);
})

function selectCommodity(commodity) {
    if (commodity === "Corn") {
        clearLayers();
        displayCornMap();
        map.setView([42,-92.5], 5)
    } else if (commodity == 'Wheat') {
        clearLayers();
        displayWheatMap();
        map.setView([38, -99], 5)
    } else if (commodity == 'Oats') {
        clearLayers();
        displayOatsMap();
        map.setView([45, -96], 5)
    } else if (commodity == 'Cotton') {
        clearLayers();
        displayCottonMap();
        map.setView([30, -92], 5)
    }
}

function clearLayers() {
    if (activeLayer != null) {
        map.removeLayer(activeLayer);
    }
}

function style() {
    return {
        fillColor: "#0F52BA",
        weight: 2,
        opacity: 1,
        color: "#0F52BA",
        fillOpacity: 0.2
    };
}

function wheatStyle() {
    return {
        fillColor: "#db8000",
        weight: 2,
        opacity: 1,
        color: "#b46c00",
        fillOpacity: 0.2
    };
}

function oatsStyle() {
    return {
        fillColor: "#e8d451",
        weight: 2,
        opacity: 1,
        color: "#b5a848",
        fillOpacity: 0.2
    };
}

function cottonStyle() {
    return {
        fillColor: "#1fd91c",
        weight: 2,
        opacity: 1,
        color: "#2bb628",
        fillOpacity: 0.2
    };
}

async function displayCornMap() {
    const response = await fetch("/static/media/corn_map.geojson");
    const data = await response.json();
    activeLayer = L.geoJson(data, {
        style: style
    }).addTo(map);
}

async function displayWheatMap() {
    const response = await fetch("/static/media/wheat_map.geojson");
    const data = await response.json();
    activeLayer = L.geoJson(data, {
        style: wheatStyle
    }).addTo(map);
}

async function displayOatsMap() {
    const response = await fetch("/static/media/oat_map.geojson");
    const data = await response.json();
    activeLayer = L.geoJson(data, {
        style: oatsStyle
    }).addTo(map);
}
  
async function displayCottonMap() {
    const response = await fetch("/static/media/cotton_map.geojson");
    const data = await response.json();
    activeLayer = L.geoJson(data, {
        style: cottonStyle
    }).addTo(map);
}

// CURRENTLY UNUSED
function displayCornMarkers() {
    // const locations = [
    //     {name:"FAIRFIELD, IA US", station: "GHCND:USC00132789", lat:41.01805, long:-91.95463},
    //     {name:"CHEROKEE, IA US", station: "GHCND:USC00131442", lat:42.7572, long:-95.537},
    //     {name:"FAYETTE, IA US", station: "GHCND:USC00132864", lat:42.88262, long:-91.83025},
    //     {name:"WINTERSET 4 N, IA US", station: "GHCND:USC00139132", lat:41.40248, long:-94.01466},
    //     {name:"OAKLAND, IA US", station: "GHCND:USC00136151", lat:41.3044, long:-95.3844}
    // ]

    // locations.forEach(location => {
    //     const marker = L.marker([location.lat, location.long]).addTo(map).bindPopup(`
    //         <b>${location.name}</b><br>
    //         ${location.lat}°, ${location.long}°<br>
    //         <a href="" class="data-link">Explore</a>
    //     `);

    //     marker.on("popupopen", function(e) {
    //         const popup = e.popup.getElement();
    //         const link = popup.querySelector(".data-link");

    //         const temp = document.getElementById("temperature-input").value;
    //         const temp_unit = document.getElementById("temperature-unit-input").value;
    //         const prcp = document.getElementById("precipitation-input").value;
    //         const prcp_unit = document.getElementById("precipitation-unit-input").value;

    //         console.log(temp);

    //         link.href = `/data/?station=${location.station}&station_name=${location.name}&temp=${temp}&temp_unit=${temp_unit}&precip=${prcp}&precip_unit=${prcp_unit}&cmd_ticker=ZC%3DF&cmd_name=Corn`;
    //     })
    // })
}


