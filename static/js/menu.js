/* Menú desplegable para pantallas pequeñas. Sin JavaScript el menú permanece visible. */
(function () {
    'use strict';

    // Se marca el documento de inmediato para que el CSS pueda plegar el menú sin parpadeos.
    document.documentElement.classList.add('js');

    document.addEventListener('DOMContentLoaded', function () {
        var boton = document.querySelector('[data-menu-toggle]');
        var menu = document.getElementById('menu-principal');
        if (!boton || !menu) {
            return;
        }

        function alternar(abrir) {
            menu.classList.toggle('is-open', abrir);
            boton.setAttribute('aria-expanded', String(abrir));
        }

        boton.addEventListener('click', function () {
            alternar(boton.getAttribute('aria-expanded') !== 'true');
        });

        document.addEventListener('keydown', function (evento) {
            if (evento.key === 'Escape' && boton.getAttribute('aria-expanded') === 'true') {
                alternar(false);
                boton.focus();
            }
        });
    });
})();
