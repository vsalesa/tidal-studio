// Aplica el tema guardado ANTES de pintar (sin parpadeo). Script clásico en <head>.
// «partitura» (el de serie) no carga nada: son las variables de style.css.
(function () {
  try {
    var id = localStorage.getItem("tidal-studio-theme");
    if (!id || id === "partitura" || !/^[a-z0-9-]+$/.test(id)) return;
    var l = document.createElement("link");
    l.rel = "stylesheet"; l.id = "theme-css"; l.href = "themes/" + id + ".css";
    document.head.appendChild(l);
  } catch (e) {}
})();
