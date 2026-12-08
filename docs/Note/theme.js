(function () {
  var saved = localStorage.getItem("theme");
  if (saved) document.documentElement.setAttribute("data-theme", saved);

  var btn = document.createElement("button");
  btn.className = "theme-toggle";
  btn.setAttribute("aria-label", "Toggle dark/light mode");

  function update() {
    var current = document.documentElement.getAttribute("data-theme");
    if (!current) {
      var prefersDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
      current = prefersDark ? "dark" : "light";
    }
    btn.textContent = current === "dark" ? "Light" : "Dark";
  }

  btn.addEventListener("click", function () {
    var current = document.documentElement.getAttribute("data-theme");
    if (!current) {
      current = window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light";
    }
    var next = current === "dark" ? "light" : "dark";
    document.documentElement.setAttribute("data-theme", next);
    localStorage.setItem("theme", next);
    update();
  });

  update();
  document.body.appendChild(btn);

  var pdf = document.createElement("button");
  pdf.className = "pdf-btn";
  pdf.textContent = "PDF";
  pdf.setAttribute("aria-label", "Save as PDF");
  pdf.addEventListener("click", function () {
    window.print();
  });
  document.body.appendChild(pdf);
})();
