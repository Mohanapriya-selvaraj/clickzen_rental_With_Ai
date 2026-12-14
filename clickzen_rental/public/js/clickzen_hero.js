(function () {
    var phrases = [
        "Photography Gear for Every Story",
        "Capture. Create. More.",
        "Cameras, Lenses & Accessories"
    ];

    var target = document.getElementById("cz-typed-text");
    if (!target) return;

    // If the visitor prefers less motion, keep the plain heading
    if (window.matchMedia &&
        window.matchMedia("(prefers-reduced-motion: reduce)").matches) {
        return;
    }

    var phraseIndex = 0;
    var charIndex = 0;
    var deleting = false;

    function tick() {
        var phrase = phrases[phraseIndex];

        if (!deleting) {
            charIndex++;
            target.textContent = phrase.slice(0, charIndex);

            if (charIndex === phrase.length) {
                deleting = true;
                setTimeout(tick, 1800);   // pause when the sentence is complete
                return;
            }
            setTimeout(tick, 70);
        } else {
            charIndex--;
            target.textContent = phrase.slice(0, charIndex);

            if (charIndex === 0) {
                deleting = false;
                phraseIndex = (phraseIndex + 1) % phrases.length;
                setTimeout(tick, 400);
                return;
            }
            setTimeout(tick, 35);
        }
    }

    target.textContent = "";
    tick();
})();
