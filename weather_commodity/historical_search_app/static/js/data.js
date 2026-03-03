const stageDropdown = document.querySelector("#stage-selection");
const variableDropdown = document.querySelector("#variable-selection");

let stageParam = new URLSearchParams(document.location.search).get("stage");
stageDropdown.value = stageParam;

let variableParam = new URLSearchParams(document.location.search).get("variable");
variableDropdown.value = variableParam;

function updateStage(selectedItem) {
    const params = new URLSearchParams(document.location.search);
    const commodity = params.get("commodity");
    const year = params.get("year");
    const lat = params.get("lat");
    const long = params.get("long");
    const stage = selectedItem.value;
    const variable = params.get("variable");

    window.location.href = `/search/fetch-data/?commodity=${commodity}&year=${year}&lat=${lat}&long=${long}&stage=${stage}&variable=${variable}`;
}

function updateVariable(selectedItem) {
    const params = new URLSearchParams(document.location.search);
    const commodity = params.get("commodity");
    const year = params.get("year");
    const lat = params.get("lat");
    const long = params.get("long");
    const stage = params.get("stage");
    const variable = selectedItem.value;

    window.location.href = `/search/fetch-data/?commodity=${commodity}&year=${year}&lat=${lat}&long=${long}&stage=${stage}&variable=${variable}`;
}