
document.addEventListener("DOMContentLoaded", function () {
    const popup = document.getElementById("schoolWelcomePopup");
    const closeBtn = document.getElementById("schoolPopupClose");
    const exploreBtn = document.getElementById("schoolPopupExplore");

    if (!popup) return;

    function closePopup() {
        popup.hidden = true;
        popup.setAttribute("aria-hidden", "true");
        document.body.classList.remove("school-popup-open");
    }

    function openPopup() {
        popup.hidden = false;
        popup.setAttribute("aria-hidden", "false");
        document.body.classList.add("school-popup-open");
        closeBtn.focus();
    }

    closeBtn.addEventListener("click", closePopup);

    popup.addEventListener("click", function (e) {
        if (e.target === popup) {
            closePopup();
        }
    });

    exploreBtn.addEventListener("click", closePopup);

    document.addEventListener("keydown", function (e) {
        if (e.key === "Escape" && !popup.hidden) {
            closePopup();
        }
    });

    window.setTimeout(openPopup, 250);
});


