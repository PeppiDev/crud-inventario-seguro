/* Cliente web local del inventario (Evaluación 4).
 *
 * Decisiones de seguridad:
 * - El token vive únicamente en una variable privada en memoria (clausura JS),
 *   nunca en localStorage, sessionStorage, cookies ni en el DOM.
 * - Todos los datos recibidos de la API se insertan con textContent y nodos DOM,
 *   nunca con innerHTML, para evitar XSS.
 * - No se duplica en el cliente la validación de rango (0-9999): las entradas
 *   inválidas llegan al servidor para verificar que la API las rechace con 400.
 */
(function () {
  'use strict';

  const API_BASE = 'http://localhost:8000';
  const CAMPOS_CONOCIDOS = ['username', 'password', 'nombre', 'categoria', 'cantidad', 'correo_proveedor'];

  // Estado en memoria del proceso del navegador (se pierde al recargar la pestaña).
  let tokenEnMemoria = null;
  let usuarioEnMemoria = null;
  let idEnEdicion = null;
  let urlAnterior = null;
  let urlSiguiente = null;
  let productosVisibles = [];
  let totalServidor = null;

  const el = {
    estadoSesion: document.getElementById('estado-sesion'),
    panelResultado: document.querySelector('.panel-resultado'),
    resMetodo: document.getElementById('res-metodo'),
    resUrl: document.getElementById('res-url'),
    resEstado: document.getElementById('res-estado'),
    resMensaje: document.getElementById('res-mensaje'),
    resErrores: document.getElementById('res-errores'),
    formLogin: document.getElementById('form-login'),
    inputUsername: document.getElementById('login-username'),
    inputPassword: document.getElementById('login-password'),
    btnLogout: document.getElementById('btn-logout'),
    formPorId: document.getElementById('form-por-id'),
    inputId: document.getElementById('input-id'),
    btnPatchId: document.getElementById('btn-patch-id'),
    btnDeleteId: document.getElementById('btn-delete-id'),
    detalleId: document.getElementById('detalle-id'),
    detalleLista: document.getElementById('detalle-lista'),
    tituloFormulario: document.getElementById('titulo-formulario'),
    avisoEdicion: document.getElementById('aviso-edicion'),
    formProducto: document.getElementById('form-producto'),
    prodNombre: document.getElementById('prod-nombre'),
    prodCategoria: document.getElementById('prod-categoria'),
    prodCantidad: document.getElementById('prod-cantidad'),
    prodCorreo: document.getElementById('prod-correo'),
    btnGuardar: document.getElementById('btn-guardar'),
    btnCancelarEdicion: document.getElementById('btn-cancelar-edicion'),
    totalProductos: document.getElementById('total-productos'),
    btnAnterior: document.getElementById('btn-anterior'),
    btnSiguiente: document.getElementById('btn-siguiente'),
    btnListar: document.getElementById('btn-listar'),
    tablaProductos: document.getElementById('tabla-productos'),
  };

  function limpiarErroresCampos() {
    for (const campo of CAMPOS_CONOCIDOS) {
      const nodo = document.getElementById('error-' + campo);
      if (nodo) {
        nodo.textContent = '';
      }
    }
    el.resErrores.replaceChildren();
  }

  function actualizarEstadoSesion() {
    if (tokenEnMemoria && usuarioEnMemoria) {
      el.estadoSesion.textContent = 'Sesión activa: ' + usuarioEnMemoria;
      el.estadoSesion.classList.add('activa');
    } else {
      el.estadoSesion.textContent = 'Sin sesión iniciada';
      el.estadoSesion.classList.remove('activa');
    }
  }

  function mensajePorEstado(status, datos) {
    const detalle = datos && typeof datos.detail === 'string' ? ' (' + datos.detail + ')' : '';
    if (status >= 200 && status < 300) {
      return 'Operación completada correctamente.';
    }
    if (status === 400) {
      return '400 Solicitud inválida: revisa los errores de validación devueltos por el servidor.';
    }
    if (status === 401) {
      return '401 No autenticado: falta iniciar sesión, el token es inválido o las credenciales son incorrectas' + detalle + '.';
    }
    if (status === 403) {
      return '403 Acceso prohibido: tienes permiso de lectura, pero no puedes modificar ni eliminar un producto ajeno' + detalle + '.';
    }
    if (status === 404) {
      return '404 No encontrado: el producto no existe o pertenece a otro operador.';
    }
    if (status === 429) {
      return '429 Demasiados intentos: se alcanzó el límite de intentos de login por minuto para esta cuenta' + detalle + '.';
    }
    return 'Respuesta HTTP ' + status + detalle + '.';
  }

  function mostrarErrores400(datos) {
    if (!datos || typeof datos !== 'object') {
      return;
    }
    if (Array.isArray(datos)) {
      for (const texto of datos) {
        const li = document.createElement('li');
        li.textContent = String(texto);
        el.resErrores.appendChild(li);
      }
      return;
    }
    for (const [campo, errores] of Object.entries(datos)) {
      if (campo === 'token') {
        continue;
      }
      const lista = Array.isArray(errores) ? errores.map(String) : [String(errores)];
      const textoUnido = lista.join(' ');
      const nodoCampo = document.getElementById('error-' + campo);
      if (nodoCampo) {
        nodoCampo.textContent = textoUnido;
      }
      const li = document.createElement('li');
      li.textContent = campo + ': ' + textoUnido;
      el.resErrores.appendChild(li);
    }
  }

  function mostrarResultado(metodo, url, status, textoEstado, mensaje, esExito) {
    el.resMetodo.textContent = metodo;
    el.resUrl.textContent = url;
    el.resEstado.textContent = textoEstado;
    el.resMensaje.textContent = mensaje;

    el.panelResultado.classList.remove('exito', 'error');
    el.panelResultado.classList.add(esExito ? 'exito' : 'error');

    el.resEstado.classList.remove('ok', 'fallo');
    el.resEstado.classList.add(esExito ? 'ok' : 'fallo');
  }

  async function peticionApi(metodo, rutaOUrl, cuerpo) {
    limpiarErroresCampos();
    const url = rutaOUrl.startsWith('http') ? rutaOUrl : API_BASE + rutaOUrl;
    const cabeceras = { Accept: 'application/json' };

    if (tokenEnMemoria) {
      cabeceras.Authorization = 'Token ' + tokenEnMemoria;
    }
    const opciones = { method: metodo, headers: cabeceras };
    if (cuerpo !== undefined) {
      cabeceras['Content-Type'] = 'application/json';
      opciones.body = JSON.stringify(cuerpo);
    }

    el.resMetodo.textContent = metodo;
    el.resUrl.textContent = url;
    el.resEstado.textContent = 'Cargando…';

    try {
      const respuesta = await fetch(url, opciones);
      let datos = null;
      if (respuesta.status !== 204) {
        const texto = await respuesta.text();
        if (texto) {
          try {
            datos = JSON.parse(texto);
          } catch (_errJson) {
            datos = null;
          }
        }
      }

      const etiquetaEstado = respuesta.status + (respuesta.statusText ? ' ' + respuesta.statusText : '');
      const mensaje = mensajePorEstado(respuesta.status, datos);
      mostrarResultado(metodo, url, respuesta.status, etiquetaEstado, mensaje, respuesta.ok);

      if (respuesta.status === 400) {
        mostrarErrores400(datos);
      }
      return { ok: respuesta.ok, status: respuesta.status, datos: datos };
    } catch (_errorRed) {
      mostrarResultado(
        metodo,
        url,
        0,
        'BLOQUEADO / ERROR DE RED',
        'Fallo de red o bloqueo CORS: el navegador impidió completar o leer la petición hacia la API. Verifica que el servidor corra en localhost:8000 y que este cliente se abra desde http://localhost:5500.',
        false
      );
      return { ok: false, status: 0, datos: null };
    }
  }

  function leerDatosFormulario(soloNoVacios) {
    const cantidadCruda = el.prodCantidad.value.trim();
    let cantidadValor = cantidadCruda;
    if (/^-?\d+$/.test(cantidadCruda)) {
      cantidadValor = Number(cantidadCruda);
    }

    const completo = {
      nombre: el.prodNombre.value.trim(),
      categoria: el.prodCategoria.value,
      cantidad: cantidadValor,
      correo_proveedor: el.prodCorreo.value.trim(),
    };

    if (!soloNoVacios) {
      return completo;
    }

    const parcial = {};
    if (el.prodNombre.value.trim() !== '') {
      parcial.nombre = completo.nombre;
    }
    if (el.prodCategoria.value !== '') {
      parcial.categoria = completo.categoria;
    }
    if (cantidadCruda !== '') {
      parcial.cantidad = completo.cantidad;
    }
    if (el.prodCorreo.value.trim() !== '') {
      parcial.correo_proveedor = completo.correo_proveedor;
    }
    return parcial;
  }

  function activarModoEdicion(producto) {
    idEnEdicion = producto.id;
    el.prodNombre.value = producto.nombre;
    el.prodCategoria.value = producto.categoria;
    el.prodCantidad.value = String(producto.cantidad);
    el.prodCorreo.value = producto.correo_proveedor;
    el.tituloFormulario.textContent = '3. Editar producto #' + producto.id;
    el.avisoEdicion.textContent = 'Editando producto #' + producto.id + ' (propietario: ' + producto.propietario + ').';
    el.avisoEdicion.hidden = false;
    el.btnGuardar.textContent = 'Guardar cambios (PATCH)';
    el.btnCancelarEdicion.hidden = false;
  }

  function salirModoEdicion() {
    idEnEdicion = null;
    el.formProducto.reset();
    el.tituloFormulario.textContent = '3. Crear producto';
    el.avisoEdicion.textContent = '';
    el.avisoEdicion.hidden = true;
    el.btnGuardar.textContent = 'Crear producto (POST)';
    el.btnCancelarEdicion.hidden = true;
  }

  function actualizarTotalVisible() {
    el.totalProductos.textContent = totalServidor === null ? '—' : String(totalServidor);
  }

  function renderizarTabla() {
    el.tablaProductos.replaceChildren();
    if (productosVisibles.length === 0) {
      const tr = document.createElement('tr');
      const td = document.createElement('td');
      td.colSpan = 7;
      td.className = 'celda-vacia';
      td.textContent = 'No hay productos visibles para mostrar.';
      tr.appendChild(td);
      el.tablaProductos.appendChild(tr);
      return;
    }

    for (const prod of productosVisibles) {
      const tr = document.createElement('tr');
      const columnas = [
        String(prod.id),
        prod.nombre,
        prod.categoria,
        String(prod.cantidad),
        prod.correo_proveedor,
        prod.propietario,
      ];
      for (const valor of columnas) {
        const td = document.createElement('td');
        td.textContent = valor;
        tr.appendChild(td);
      }

      const tdAcciones = document.createElement('td');
      const contenedor = document.createElement('div');
      contenedor.className = 'acciones';

      const btnEditar = document.createElement('button');
      btnEditar.type = 'button';
      btnEditar.className = 'btn btn-secundario btn-pequeno';
      btnEditar.textContent = 'Editar';
      btnEditar.addEventListener('click', function () {
        activarModoEdicion(prod);
      });

      const btnEliminar = document.createElement('button');
      btnEliminar.type = 'button';
      btnEliminar.className = 'btn btn-peligro btn-pequeno';
      btnEliminar.textContent = 'Eliminar';
      btnEliminar.addEventListener('click', function () {
        eliminarPorId(prod.id);
      });

      contenedor.appendChild(btnEditar);
      contenedor.appendChild(btnEliminar);
      tdAcciones.appendChild(contenedor);
      tr.appendChild(tdAcciones);
      el.tablaProductos.appendChild(tr);
    }
  }

  function mostrarDetalleProducto(producto) {
    el.detalleLista.replaceChildren();
    const pares = [
      ['ID', String(producto.id)],
      ['Nombre', producto.nombre],
      ['Categoría', producto.categoria],
      ['Cantidad', String(producto.cantidad)],
      ['Correo proveedor', producto.correo_proveedor],
      ['Propietario', producto.propietario],
    ];
    for (const [etiqueta, valor] of pares) {
      const dt = document.createElement('dt');
      dt.textContent = etiqueta;
      const dd = document.createElement('dd');
      dd.textContent = valor;
      el.detalleLista.appendChild(dt);
      el.detalleLista.appendChild(dd);
    }
    el.detalleId.hidden = false;
  }

  async function listarProductos(rutaOUrl) {
    const destino = typeof rutaOUrl === 'string' ? rutaOUrl : '/api/productos/';
    const res = await peticionApi('GET', destino);
    if (res.ok && res.datos) {
      productosVisibles = Array.isArray(res.datos.results) ? res.datos.results : [];
      totalServidor = typeof res.datos.count === 'number' ? res.datos.count : productosVisibles.length;
      urlAnterior = res.datos.previous || null;
      urlSiguiente = res.datos.next || null;
      el.btnAnterior.disabled = !urlAnterior;
      el.btnSiguiente.disabled = !urlSiguiente;
      actualizarTotalVisible();
      renderizarTabla();
    }
  }

  async function eliminarPorId(id) {
    const idLimpio = encodeURIComponent(String(id).trim());
    const res = await peticionApi('DELETE', '/api/productos/' + idLimpio + '/');
    if (res.status === 204) {
      const existiaEnLista = productosVisibles.some(function (p) {
        return String(p.id) === String(id).trim();
      });
      productosVisibles = productosVisibles.filter(function (p) {
        return String(p.id) !== String(id).trim();
      });
      if (existiaEnLista && typeof totalServidor === 'number' && totalServidor > 0) {
        totalServidor -= 1;
        actualizarTotalVisible();
      }
      if (idEnEdicion !== null && String(idEnEdicion) === String(id).trim()) {
        salirModoEdicion();
      }
      renderizarTabla();
    }
  }

  el.formLogin.addEventListener('submit', async function (evento) {
    evento.preventDefault();
    const username = el.inputUsername.value.trim();
    const password = el.inputPassword.value;
    const res = await peticionApi('POST', '/api/token/', {
      username: username,
      password: password,
    });
    el.inputPassword.value = '';
    if (res.ok && res.datos && typeof res.datos.token === 'string') {
      tokenEnMemoria = res.datos.token;
      usuarioEnMemoria = username;
      el.resMensaje.textContent = 'Sesión iniciada como ' + username + '. Token guardado solo en memoria JS.';
      actualizarEstadoSesion();
    }
  });

  el.btnLogout.addEventListener('click', async function () {
    await peticionApi('DELETE', '/api/token/');
    tokenEnMemoria = null;
    usuarioEnMemoria = null;
    productosVisibles = [];
    totalServidor = null;
    urlAnterior = null;
    urlSiguiente = null;
    el.btnAnterior.disabled = true;
    el.btnSiguiente.disabled = true;
    el.detalleId.hidden = true;
    salirModoEdicion();
    actualizarEstadoSesion();
    actualizarTotalVisible();
    renderizarTabla();
  });

  el.formProducto.addEventListener('submit', async function (evento) {
    evento.preventDefault();
    const datos = leerDatosFormulario(false);
    if (idEnEdicion !== null) {
      const res = await peticionApi('PATCH', '/api/productos/' + encodeURIComponent(String(idEnEdicion)) + '/', datos);
      if (res.ok && res.datos) {
        productosVisibles = productosVisibles.map(function (p) {
          return p.id === res.datos.id ? res.datos : p;
        });
        renderizarTabla();
        salirModoEdicion();
      }
      return;
    }

    const res = await peticionApi('POST', '/api/productos/', datos);
    if (res.status === 201 && res.datos) {
      productosVisibles.unshift(res.datos);
      if (typeof totalServidor === 'number') {
        totalServidor += 1;
      } else {
        totalServidor = productosVisibles.length;
      }
      actualizarTotalVisible();
      renderizarTabla();
      el.formProducto.reset();
    }
  });

  el.btnCancelarEdicion.addEventListener('click', function () {
    limpiarErroresCampos();
    salirModoEdicion();
  });

  el.formPorId.addEventListener('submit', async function (evento) {
    evento.preventDefault();
    const id = el.inputId.value.trim();
    if (!id) {
      return;
    }
    const res = await peticionApi('GET', '/api/productos/' + encodeURIComponent(id) + '/');
    if (res.ok && res.datos) {
      mostrarDetalleProducto(res.datos);
    } else {
      el.detalleId.hidden = true;
    }
  });

  el.btnPatchId.addEventListener('click', async function () {
    const id = el.inputId.value.trim();
    if (!id) {
      return;
    }
    const cambios = leerDatosFormulario(true);
    const cuerpo = Object.keys(cambios).length > 0 ? cambios : { nombre: 'Intento de edición' };
    const res = await peticionApi('PATCH', '/api/productos/' + encodeURIComponent(id) + '/', cuerpo);
    if (res.ok && res.datos) {
      mostrarDetalleProducto(res.datos);
      productosVisibles = productosVisibles.map(function (p) {
        return p.id === res.datos.id ? res.datos : p;
      });
      renderizarTabla();
    }
  });

  el.btnDeleteId.addEventListener('click', async function () {
    const id = el.inputId.value.trim();
    if (!id) {
      return;
    }
    await eliminarPorId(id);
  });

  el.btnListar.addEventListener('click', function () {
    listarProductos('/api/productos/');
  });

  el.btnAnterior.addEventListener('click', function () {
    if (urlAnterior) {
      listarProductos(urlAnterior);
    }
  });

  el.btnSiguiente.addEventListener('click', function () {
    if (urlSiguiente) {
      listarProductos(urlSiguiente);
    }
  });

  actualizarEstadoSesion();
})();
