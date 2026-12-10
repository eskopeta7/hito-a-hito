// Capas base comunes a todos los mapas.
window.HitoMapas = (function () {
  function wmtsIGN(servicio, capa, formato) {
    return 'https://www.ign.es/wmts/' + servicio + '?service=WMTS&request=GetTile&version=1.0.0' +
      '&layer=' + capa + '&style=default&tilematrixset=GoogleMapsCompatible&format=' + formato +
      '&tilematrix={z}&tilerow={y}&tilecol={x}';
  }
  var IGN = '© <a href="https://www.ign.es">Instituto Geográfico Nacional</a>';

  function crear(id, opciones) {
    var mapa = L.map(id, Object.assign({ scrollWheelZoom: false, zoomSnap: 0.5 }, opciones || {}));
    var capas = {
      'Topográfico IGN': L.tileLayer(wmtsIGN('mapa-raster', 'MTN', 'image/jpeg'), { maxZoom: 18, maxNativeZoom: 17, attribution: IGN }),
      'OpenTopoMap': L.tileLayer('https://{s}.tile.opentopomap.org/{z}/{x}/{y}.png', { maxZoom: 17, attribution: '© OpenStreetMap, © OpenTopoMap (CC-BY-SA)' }),
      'Ortofoto PNOA': L.tileLayer(wmtsIGN('pnoa-ma', 'OI.OrthoimageCoverage', 'image/jpeg'), { maxZoom: 19, attribution: 'PNOA ' + IGN })
    };
    capas['Topográfico IGN'].addTo(mapa);
    L.control.layers(capas, null, { position: 'topright' }).addTo(mapa);
    L.control.scale({ imperial: false }).addTo(mapa);
    // La rueda del ratón solo hace zoom después de hacer clic en el mapa
    mapa.on('click', function () { mapa.scrollWheelZoom.enable(); });
    mapa.on('mouseout', function () { mapa.scrollWheelZoom.disable(); });
    return mapa;
  }

  // Línea de track con contorno blanco, estilo guía impresa
  function track(latlngs, color) {
    return L.layerGroup([
      L.polyline(latlngs, { color: '#fff', weight: 7, opacity: 0.9 }),
      L.polyline(latlngs, { color: color || '#b8321f', weight: 4, opacity: 1 })
    ]);
  }

  function marcaNumero(latlng, texto, clase) {
    return L.marker(latlng, {
      icon: L.divIcon({ className: 'marca-num ' + (clase || ''), html: '<span>' + texto + '</span>', iconSize: [28, 28], iconAnchor: [14, 14] })
    });
  }

  return { crear: crear, track: track, marcaNumero: marcaNumero };
})();
