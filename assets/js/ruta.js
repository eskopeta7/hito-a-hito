(function () {
  var datos = JSON.parse(document.getElementById('datos-ruta').textContent);
  var fotos = datos.fotos || [];
  var num = function (n, d) { return n.toLocaleString('es-ES', { minimumFractionDigits: d || 0, maximumFractionDigits: d || 0 }); };

  // ------------------------------------------------------------------ mapa
  var mapa = HitoMapas.crear('mapa-ruta');
  if (datos.limites) mapa.fitBounds(datos.limites, { padding: [30, 30] });
  var cursor = L.circleMarker([0, 0], { radius: 7, color: '#fff', weight: 3, fillColor: '#26231e', fillOpacity: 1 });

  fetch(datos.base + 'track.json').then(function (r) { return r.json(); }).then(function (pts) {
    var latlngs = pts.map(function (p) { return [p[0], p[1]]; });
    HitoMapas.track(latlngs).addTo(mapa);
    mapa.fitBounds(L.latLngBounds(latlngs), { padding: [30, 30] });

    // Puntos kilométricos
    var siguiente = 1;
    pts.forEach(function (p) {
      if (p[3] >= siguiente) {
        L.marker([p[0], p[1]], { interactive: false, icon: L.divIcon({ className: 'marca-km', html: siguiente, iconSize: [18, 18], iconAnchor: [9, 9] }) }).addTo(mapa);
        siguiente++;
      }
    });
    var ini = pts[0], fin = pts[pts.length - 1];
    var cerrada = mapa.distance([ini[0], ini[1]], [fin[0], fin[1]]) < 300;
    if (!cerrada) HitoMapas.marcaNumero([fin[0], fin[1]], 'F', 'marca-fin').bindTooltip('Llegada').addTo(mapa);
    HitoMapas.marcaNumero([ini[0], ini[1]], cerrada ? 'S/F' : 'S', 'marca-salida').bindTooltip(cerrada ? 'Salida y llegada' : 'Salida').addTo(mapa);

    dibujarPerfil(pts);
    var anchoPrevio = document.getElementById('perfil').clientWidth;
    window.addEventListener('resize', function () {
      var w = document.getElementById('perfil').clientWidth;
      if (w !== anchoPrevio) { anchoPrevio = w; dibujarPerfil(pts); }
    });
  });

  // Fotos con GPS en el mapa
  fotos.forEach(function (f, i) {
    if (!f.gps) return;
    L.marker(f.gps, { icon: L.divIcon({ className: 'marca-foto', html: '<img src="' + datos.base + 'fotos/mini/' + f.archivo + '" alt="">', iconSize: [38, 38], iconAnchor: [19, 19] }) })
      .on('click', function () { abrirVisor(i); }).addTo(mapa);
  });

  // ---------------------------------------------------------------- perfil
  function dibujarPerfil(pts) {
    var caja = document.getElementById('perfil');
    var lectura = document.getElementById('perfil-lectura');
    var W = caja.clientWidth, H = caja.clientHeight, m = { i: 46, d: 12, a: 12, b: 26 };
    var kmMax = pts[pts.length - 1][3];
    var eles = pts.map(function (p) { return p[2]; });
    var eMin = Math.min.apply(null, eles), eMax = Math.max.apply(null, eles);
    var paso = (eMax - eMin) > 400 ? 200 : (eMax - eMin) > 150 ? 100 : 50;
    var y0 = Math.floor(eMin / paso) * paso, y1 = Math.ceil(eMax / paso) * paso;
    if (y1 === y0) y1 += paso;
    var X = function (km) { return m.i + (km / kmMax) * (W - m.i - m.d); };
    var Y = function (e) { return m.a + (1 - (e - y0) / (y1 - y0)) * (H - m.a - m.b); };

    var svg = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="Perfil de elevación">';
    for (var e = y0; e <= y1; e += paso) {
      svg += '<line class="rejilla" x1="' + m.i + '" x2="' + (W - m.d) + '" y1="' + Y(e) + '" y2="' + Y(e) + '"/>';
      svg += '<text class="eje" x="' + (m.i - 6) + '" y="' + (Y(e) + 4) + '" text-anchor="end">' + num(e) + '</text>';
    }
    var pasoKm = [1, 2, 5, 10].find(function (p) { return (W - m.i - m.d) / (kmMax / p) >= 42; }) || 20;
    for (var k = 0; k <= kmMax; k += pasoKm) {
      svg += '<text class="eje" x="' + X(k) + '" y="' + (H - 6) + '" text-anchor="middle">' + k + (k === 0 ? ' km' : '') + '</text>';
    }
    var d = pts.map(function (p, i) { return (i ? 'L' : 'M') + X(p[3]).toFixed(1) + ',' + Y(p[2]).toFixed(1); }).join('');
    svg += '<path class="relleno" d="' + d + 'L' + X(kmMax) + ',' + Y(y0) + 'L' + X(0) + ',' + Y(y0) + 'Z"/>';
    svg += '<path class="linea" d="' + d + '"/>';
    svg += '<line class="guia" y1="' + m.a + '" y2="' + (H - m.b) + '" style="display:none"/>';
    svg += '</svg>';
    caja.innerHTML = svg;

    var guia = caja.querySelector('.guia');
    function mover(ev) {
      var r = caja.getBoundingClientRect();
      var x = ((ev.touches ? ev.touches[0].clientX : ev.clientX) - r.left) / r.width * W;
      var km = Math.max(0, Math.min(kmMax, (x - m.i) / (W - m.i - m.d) * kmMax));
      var p = pts.reduce(function (a, b) { return Math.abs(b[3] - km) < Math.abs(a[3] - km) ? b : a; });
      guia.setAttribute('x1', X(p[3])); guia.setAttribute('x2', X(p[3])); guia.style.display = '';
      lectura.textContent = 'km ' + num(p[3], 1) + ' · ' + num(p[2]) + ' m';
      cursor.setLatLng([p[0], p[1]]).addTo(mapa);
    }
    function salir() { guia.style.display = 'none'; lectura.textContent = ''; cursor.remove(); }
    caja.addEventListener('mousemove', mover);
    caja.addEventListener('touchmove', mover, { passive: true });
    caja.addEventListener('mouseleave', salir);
    caja.addEventListener('touchend', salir);
  }

  // ----------------------------------------------------------------- visor
  var visor = document.getElementById('visor');
  var actual = 0;
  function abrirVisor(i) {
    if (!fotos.length) return;
    actual = (i + fotos.length) % fotos.length;
    var f = fotos[actual];
    visor.querySelector('img').src = datos.base + 'fotos/' + f.archivo;
    visor.querySelector('img').alt = f.pie || '';
    visor.querySelector('figcaption').textContent = (f.pie ? f.pie + ' · ' : '') + (actual + 1) + ' / ' + fotos.length;
    if (!visor.open) visor.showModal();
  }
  document.querySelectorAll('.galeria a[data-indice]').forEach(function (a) {
    a.addEventListener('click', function (ev) { ev.preventDefault(); abrirVisor(+a.dataset.indice); });
  });
  visor.querySelector('.visor-cerrar').onclick = function () { visor.close(); };
  visor.querySelector('.visor-ant').onclick = function () { abrirVisor(actual - 1); };
  visor.querySelector('.visor-sig').onclick = function () { abrirVisor(actual + 1); };
  visor.addEventListener('click', function (ev) { if (ev.target === visor) visor.close(); });
  document.addEventListener('keydown', function (ev) {
    if (!visor.open) return;
    if (ev.key === 'ArrowLeft') abrirVisor(actual - 1);
    if (ev.key === 'ArrowRight') abrirVisor(actual + 1);
  });
})();
