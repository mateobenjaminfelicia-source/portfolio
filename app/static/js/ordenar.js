/* ordenar.js — reordenar tarjetas arrastrando o con flechitas (solo en modo edición).
 *
 * Cómo se usa desde el HTML:
 *   <div data-ordenable="proyectos" data-url="/admin/proyectos/ordenar">   ← la lista
 *     <article data-id="3"> ... <button data-asa> <button data-mover="arriba"> ...   ← cada tarjeta
 *
 * Cómo funciona:
 *   1. Mover en pantalla: se cambia el lugar del elemento en el DOM (insertBefore).
 *   2. Guardar: se manda al servidor la lista de ids en el orden nuevo (fetch + JSON).
 *      El servidor (routes/admin.py → ordenar) renumera la columna `orden` en la base.
 *
 * El arrastre usa Pointer Events, que funcionan igual con mouse, dedo y lápiz. (El "drag and drop"
 * nativo de HTML5 no funciona con el dedo en los celulares.)
 */
(function () {
  var meta = document.querySelector('meta[name="csrf-token"]');
  var token = meta ? meta.content : '';

  /* Aviso chiquito abajo a la derecha: "Orden guardado" o el error */
  function avisar(texto, error) {
    var p = document.createElement('p');
    p.className = 'aviso-orden' + (error ? ' error' : '');
    p.setAttribute('role', 'status');
    p.textContent = texto;
    document.body.appendChild(p);
    setTimeout(function () { p.remove(); }, 2200);
  }

  document.querySelectorAll('[data-ordenable]').forEach(function (lista) {
    // Solo los hijos DIRECTOS con data-id son tarjetas (así no se mezclan listas anidadas)
    function tarjetas() {
      return Array.prototype.filter.call(lista.children, function (el) { return el.dataset.id; });
    }

    function guardar() {
      fetch(lista.dataset.url, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token },  // Flask-WTF valida el token
        body: JSON.stringify({ orden: tarjetas().map(function (t) { return t.dataset.id; }) })
      }).then(function (r) {
        if (!r.ok) throw new Error(r.status);
        avisar('Orden guardado');
      }).catch(function () {
        avisar('No se pudo guardar el orden. Recargá la página.', true);
      });
    }

    /* FLECHITAS: intercambian la tarjeta con su vecina */
    lista.addEventListener('click', function (e) {
      var boton = e.target.closest('[data-mover]');
      if (!boton || !lista.contains(boton)) return;
      var tarjeta = boton.closest('[data-id]');
      var antes = tarjeta.previousElementSibling, despues = tarjeta.nextElementSibling;
      if (boton.dataset.mover === 'arriba' && antes && antes.dataset.id) lista.insertBefore(tarjeta, antes);
      else if (boton.dataset.mover === 'abajo' && despues && despues.dataset.id) lista.insertBefore(despues, tarjeta);
      else return;                                   // ya estaba primera/última: no hay nada que guardar
      boton.focus();                                 // el foco sigue a la tarjeta (sirve con teclado)
      guardar();
    });

    /* ARRASTRE: se agarra desde la manija [data-asa] */
    lista.addEventListener('pointerdown', function (e) {
      var asa = e.target.closest('[data-asa]');
      if (!asa || !lista.contains(asa)) return;
      var tarjeta = asa.closest('[data-id]');
      var inicial = tarjetas().indexOf(tarjeta);
      e.preventDefault();
      tarjeta.classList.add('arrastrando');
      // Escuchamos en todo el documento (no solo en la manija): al mover la tarjeta en el DOM
      // la manija se "despega" un instante y dejaría de recibir los eventos del puntero.

      function mover(ev) {
        // ¿Sobre qué tarjeta está el puntero ahora?
        var debajo = document.elementFromPoint(ev.clientX, ev.clientY);
        var otra = debajo && debajo.closest('[data-id]');
        if (!otra || otra === tarjeta || otra.parentNode !== lista) return;
        // Si venía de antes, se ubica después de la otra; si venía de después, antes.
        // Así funciona igual en listas (vertical) y en grillas (filas y columnas).
        var veniaDeAntes = tarjetas().indexOf(tarjeta) < tarjetas().indexOf(otra);
        lista.insertBefore(tarjeta, veniaDeAntes ? otra.nextElementSibling : otra);
      }
      function soltar() {
        document.removeEventListener('pointermove', mover);
        document.removeEventListener('pointerup', soltar);
        document.removeEventListener('pointercancel', soltar);
        tarjeta.classList.remove('arrastrando');
        if (tarjetas().indexOf(tarjeta) !== inicial) guardar();   // solo si de verdad cambió
      }
      document.addEventListener('pointermove', mover);
      document.addEventListener('pointerup', soltar);
      document.addEventListener('pointercancel', soltar);
    });
  });
})();
