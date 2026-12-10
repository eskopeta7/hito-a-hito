(function () {
  var datos = JSON.parse(document.getElementById('datos-portada').textContent);
  var mapa = HitoMapas.crear('mapa-portada');
  // Encuadre por defecto: Sierra Norte de Madrid
  mapa.fitBounds([[40.85, -3.95], [41.17, -3.35]]);
  var grupo = L.featureGroup().addTo(mapa);
  var colores = { 'Fácil': '#3d7a46', 'Moderada': '#b8321f', 'Difícil': '#6b2a6e' };

  datos.forEach(function (r) {
    var popup = '<a class="popup-ruta" href="' + r.url + '"><small>Ruta ' + r.numero + '</small><strong>' + r.titulo +
      '</strong><span>' + r.distancia + ' km · +' + r.desnivel + ' m · ' + r.dificultad + '</span></a>';
    fetch(r.track).then(function (res) { return res.json(); }).then(function (pts) {
      var linea = HitoMapas.track(pts.map(function (p) { return [p[0], p[1]]; }), colores[r.dificultad]);
      linea.eachLayer(function (l) { l.bindPopup(popup); });
      linea.addTo(grupo);
    });
    if (r.inicio) HitoMapas.marcaNumero(r.inicio, r.numero).bindPopup(popup).addTo(grupo);
  });
})();
