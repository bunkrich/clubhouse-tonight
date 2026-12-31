(function () {
var d = document;
function go() {
var m = /^#e(\d+)$/.exec(location.hash), el = m && d.getElementById("e" + m[1]);
if (!el) return;
el.open = true;
el.scrollIntoView();
var s = el.querySelector("summary");
if (s) s.focus({ preventScroll: true });
}
addEventListener("hashchange", go);
go();
addEventListener("load", function () { setTimeout(go, 0); });
})();
