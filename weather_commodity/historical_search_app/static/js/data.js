const stageDropdown = document.querySelector("#stage-selection");
const variableDropdown = document.querySelector("#variable-selection");
const energyDropdown = document.querySelector("#energy-selection");

let stageParam = new URLSearchParams(document.location.search).get("stage");
stageDropdown.value = stageParam;

let variableParam = new URLSearchParams(document.location.search).get("variable");
variableDropdown.value = variableParam;

let energyParam = new URLSearchParams(document.location.search).get("energy");
energyDropdown.value = energyParam;

function updateStage(selectedItem) {
    const params = new URLSearchParams(document.location.search);
    const commodity = params.get("commodity");
    const year = params.get("year");
    const lat = params.get("lat");
    const long = params.get("long");
    const stage = selectedItem.value;
    const variable = params.get("variable");
    const energy = params.get("energy");

    window.location.href = `/search/fetch-data/?commodity=${commodity}&year=${year}&lat=${lat}&long=${long}&stage=${stage}&variable=${variable}&energy=${energy}`;
}

function updateVariable(selectedItem) {
    const params = new URLSearchParams(document.location.search);
    const commodity = params.get("commodity");
    const year = params.get("year");
    const lat = params.get("lat");
    const long = params.get("long");
    const stage = params.get("stage");
    const variable = selectedItem.value;
    const energy = params.get("energy");

    window.location.href = `/search/fetch-data/?commodity=${commodity}&year=${year}&lat=${lat}&long=${long}&stage=${stage}&variable=${variable}&energy=${energy}`;
}

function updateEnergy(selectedItem) {
    const params = new URLSearchParams(document.location.search);
    params.set("energy", selectedItem.value);
    
    window.location.href = `/search/fetch-data/?${params.toString()}`;
}