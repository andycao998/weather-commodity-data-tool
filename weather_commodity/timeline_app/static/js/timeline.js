const range1 = document.getElementById('range1');
const range2 = document.getElementById('range2');

customElements.whenDefined('sl-range').then(() => {
  // Add a constructable stylesheet to range2 because we can't
  // get to the <input> pseudo-elements from outside
    const stylesheet = new CSSStyleSheet();
    stylesheet.replaceSync(`
        input[type="range"]::-webkit-slider-thumb {
        pointer-events: auto !important;
        }
        
        input[type="range"]::-moz-range-thumb {
        pointer-events: auto !important;
        }
    `);
    
    range2.shadowRoot.adoptedStyleSheets.push(stylesheet);

    const params = new URLSearchParams(window.location.search);
    const minYear = params.get("year_min");
    const maxYear = params.get("year_max");
    if (minYear != null) {
        range1.value = Number(minYear);
    }
    if (maxYear != null) {
        console.log(maxYear);
        range2.value = Number(maxYear);
    }
});

// Prevent the handles being able to swap places
range1.addEventListener('sl-input', (e) => {
    if (e.target.value > range2.value - 1) {
        range1.value = range2.value - 1;
    }
});

range2.addEventListener('sl-input', (e) => {
    if (e.target.value < range1.value + 1) {
        range2.value = range1.value + 1;
    }
});

range1.addEventListener('sl-change', (e) => {
    updateYearRange();
});

range2.addEventListener('sl-change', (e) => {
    updateYearRange();
});

function updateYearRange() {
    const params = new URLSearchParams(window.location.search);

    params.set("year_min", range1.value);
    params.set("year_max", range2.value);

    window.location.search = params.toString();
}

function updateCommodity(name) {
    const params = new URLSearchParams(window.location.search);

    params.set("commodity", name.value);

    window.location.search = params.toString();
}