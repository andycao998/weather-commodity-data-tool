function getCookie(name) {
    let cookie_val = null;

    if (document.cookie){
        document.cookie.split(';').forEach(cookie => {
            cookie = cookie.trim();
            if (cookie.startsWith(name + '='))
                cookie_val = decodeURIComponent(cookie.substring(name.length + 1));
        });
    }
    return cookie_val;
}

document.addEventListener('DOMContentLoaded', function() {
    const save_search_button = document.getElementById('save-search-btn');
    if (!save_search_button) return;

    save_search_button.addEventListener('click', function() {
        save_search_button.disabled = true;

        fetch('/save_search/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/x-www-form-urlencoded',
                'X-CSRFToken': getCookie('csrftoken'),
            },
            body: 'saved_url=' + encodeURIComponent(window.location.href)
        })
        .then(response => response.json())
        .then(data => {
            if (data.status === 'success') {
                save_search_button.textContent = 'Saved';
            } else if (data.status === 'failed') {
                save_search_button.textContent = 'Already Saved or Invalid';
            } else {
                save_search_button.textContent = 'Error';
                save_search_button.disabled = false;
            }
        })
        .catch(() => {
            save_search_button.textContent = 'Error';
            save_search_button.disabled = false;
        });
    });
});