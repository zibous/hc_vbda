if (localStorage.getItem('vd-theme') === 'light') {
    document.documentElement.classList.add('light-early');
}
(function () {
    var c = localStorage.getItem('vd-bg');
    if (c) {
        var d = document.documentElement.style;
        d.setProperty('--bg', c);
        var r = parseInt(c.slice(1, 3), 16),
            g = parseInt(c.slice(3, 5), 16),
            b = parseInt(c.slice(5, 7), 16);
        var lum = (r * 299 + g * 587 + b * 114) / 1000;
        var light = lum > 128;
        var f = light ? -1 : 1;
        var boost = lum < 30 ? 1.5 : 1;
        function adj(v, a) { return Math.max(0, Math.min(255, v + Math.round(a * f * boost))) }
        d.setProperty('--bg2', 'rgb(' + adj(r, 22) + ',' + adj(g, 22) + ',' + adj(b, 22) + ')');
        d.setProperty('--bg3', 'rgb(' + adj(r, 40) + ',' + adj(g, 40) + ',' + adj(b, 40) + ')');
        d.setProperty('--border', 'rgb(' + adj(r, 55) + ',' + adj(g, 55) + ',' + adj(b, 55) + ')');
    }
})();
