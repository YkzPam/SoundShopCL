const URL_API = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8001/api/v0').replace(/\/$/, '')
const CLAVE_SESION = 'soundshop_tokens'

export class ErrorAPI extends Error {
  constructor(estado, mensaje, campos = {}) {
    super(mensaje)
    this.estado = estado
    this.campos = campos
  }
}

let alExpirar = () => {}

const sesion = {
  obtener() {
    try {
      return JSON.parse(sessionStorage.getItem(CLAVE_SESION))
    } catch {
      return null
    }
  },
  guardar(tokens) {
    sessionStorage.setItem(CLAVE_SESION, JSON.stringify(tokens))
  },
  cerrar() {
    sessionStorage.removeItem(CLAVE_SESION)
  },
}

async function leerJSON(respuesta) {
  if (respuesta.status === 204) return null
  try {
    return await respuesta.json()
  } catch {
    return null
  }
}

function crearError(estado, cuerpo) {
  const detalle = cuerpo && typeof cuerpo.detail === 'string' ? cuerpo.detail : null
  if (estado === 400) {
    const campos = cuerpo && typeof cuerpo === 'object' ? cuerpo : {}
    return new ErrorAPI(400, 'Revisa los campos marcados antes de guardar.', campos)
  }
  if (estado === 403) {
    return new ErrorAPI(403, 'Acceso denegado: tu perfil no tiene permiso para realizar esta acción.')
  }
  if (estado === 404) return new ErrorAPI(404, detalle || 'El producto solicitado no existe.')
  if (estado >= 500) {
    return new ErrorAPI(estado, 'Ocurrió un error interno en el servidor. Intenta nuevamente más tarde.')
  }
  return new ErrorAPI(estado, detalle || `La API respondió con el código ${estado}.`)
}

async function enviar(ruta, metodo, datos, token) {
  const encabezados = {}
  if (datos !== undefined) encabezados['Content-Type'] = 'application/json'
  if (token) encabezados.Authorization = `Bearer ${token}`
  try {
    return await fetch(`${URL_API}${ruta}`, {
      method: metodo,
      headers: encabezados,
      body: datos !== undefined ? JSON.stringify(datos) : undefined,
    })
  } catch {
    throw new ErrorAPI(0, 'No fue posible conectar con el servidor de SoundShop. Verifica que Django esté en ejecución.')
  }
}

async function renovarToken() {
  const tokens = sesion.obtener()
  if (!tokens?.refresh) return false
  const respuesta = await enviar('/auth/refresh/', 'POST', { refresh: tokens.refresh })
  if (!respuesta.ok) return false
  const datos = await respuesta.json()
  sesion.guardar({ ...tokens, access: datos.access })
  return true
}

async function solicitar(ruta, metodo = 'GET', datos = undefined, reintentar = true) {
  const respuesta = await enviar(ruta, metodo, datos, sesion.obtener()?.access)
  if (respuesta.status === 401 && reintentar && (await renovarToken())) {
    return solicitar(ruta, metodo, datos, false)
  }
  const cuerpo = await leerJSON(respuesta)
  if (respuesta.status === 401) {
    sesion.cerrar()
    alExpirar()
    throw new ErrorAPI(401, 'Tu sesión expiró o el token no es válido. Inicia sesión nuevamente.')
  }
  if (!respuesta.ok) throw crearError(respuesta.status, cuerpo)
  return cuerpo
}

const APIServiceProductos = {
  async iniciarSesion(username, password) {
    const respuesta = await enviar('/auth/login/', 'POST', { username, password })
    const cuerpo = await leerJSON(respuesta)
    if (respuesta.status === 401 || respuesta.status === 400) {
      throw new ErrorAPI(401, 'Usuario o contraseña incorrectos.')
    }
    if (!respuesta.ok) throw crearError(respuesta.status, cuerpo)
    sesion.guardar(cuerpo)
    return this.usuarioActual()
  },

  cerrarSesion() {
    sesion.cerrar()
  },

  haySesion() {
    return Boolean(sesion.obtener()?.access)
  },

  alExpirarSesion(funcion) {
    alExpirar = funcion
  },

  usuarioActual() {
    return solicitar('/auth/me/')
  },

  listar(busqueda = '') {
    const parametros = busqueda ? `?q=${encodeURIComponent(busqueda)}` : ''
    return solicitar(`/productos/${parametros}`)
  },

  consultar(id) {
    return solicitar(`/productos/${id}/`)
  },

  crear(producto) {
    return solicitar('/productos/', 'POST', producto)
  },

  actualizar(id, producto) {
    return solicitar(`/productos/${id}/`, 'PUT', producto)
  },

  actualizarParcial(id, cambios) {
    return solicitar(`/productos/${id}/`, 'PATCH', cambios)
  },

  eliminar(id) {
    return solicitar(`/productos/${id}/`, 'DELETE')
  },

  categorias() {
    return solicitar('/categorias/')
  },

  marcas() {
    return solicitar('/marcas/')
  },

  proveedores() {
    return solicitar('/proveedores/')
  },
}

export default APIServiceProductos
