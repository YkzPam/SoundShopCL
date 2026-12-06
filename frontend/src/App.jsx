import { useEffect, useState } from 'react'
import APIServiceProductos from './services/APIServiceProductos'
import Login from './components/Login'
import ListaProductos from './components/ListaProductos'
import DetalleProducto from './components/DetalleProducto'
import FormularioProducto from './components/FormularioProducto'

function App() {
  const [usuario, setUsuario] = useState(null)
  const [verificando, setVerificando] = useState(APIServiceProductos.haySesion())
  const [vista, setVista] = useState({ nombre: 'lista' })
  const [aviso, setAviso] = useState(null)

  function mostrarAviso(tipo, texto) {
    setAviso({ tipo, texto })
  }

  useEffect(() => {
    APIServiceProductos.alExpirarSesion(() => {
      setUsuario(null)
      setVista({ nombre: 'lista' })
      setAviso({ tipo: 'error', texto: 'Tu sesión expiró o el token no es válido. Inicia sesión nuevamente.' })
    })
    if (!APIServiceProductos.haySesion()) return
    APIServiceProductos.usuarioActual()
      .then(setUsuario)
      .catch(() => APIServiceProductos.cerrarSesion())
      .finally(() => setVerificando(false))
  }, [])

  function ir(nombre, id = null) {
    setAviso(null)
    setVista({ nombre, id })
  }

  function cerrarSesion() {
    APIServiceProductos.cerrarSesion()
    setUsuario(null)
    setVista({ nombre: 'lista' })
    setAviso({ tipo: 'exito', texto: 'Sesión cerrada.' })
  }

  function productoGuardado(producto, editado) {
    setVista({ nombre: 'detalle', id: producto.id })
    mostrarAviso('exito', editado ? 'Producto actualizado (PUT).' : `Producto creado con ID ${producto.id} (POST).`)
  }

  if (verificando) return <p className="texto-suave centro">Verificando sesión…</p>

  if (!usuario) {
    return (
      <Login
        aviso={aviso}
        alIngresar={(datos) => {
          setUsuario(datos)
          setAviso(null)
        }}
      />
    )
  }

  return (
    <div className="aplicacion">
      <header className="barra-superior">
        <div className="marca">
          <span aria-hidden="true">◎</span> soundshop
          <small>Gestión React · /api/v0/</small>
        </div>
        <div className="sesion">
          <span>
            {usuario.username}
            <small>{usuario.rol}</small>
          </span>
          <button className="boton" onClick={cerrarSesion}>Cerrar sesión</button>
        </div>
      </header>
      <main className="contenido">
        {aviso && (
          <div className={`aviso aviso-${aviso.tipo}`} role="status">
            {aviso.texto}
            <button className="cerrar" onClick={() => setAviso(null)} aria-label="Cerrar aviso">×</button>
          </div>
        )}
        {!usuario.permisos.ver ? (
          <div className="aviso aviso-error" role="alert">
            Acceso denegado: tu cuenta no tiene permiso para consultar productos.
          </div>
        ) : vista.nombre === 'detalle' ? (
          <DetalleProducto
            key={vista.id}
            id={vista.id}
            permisos={usuario.permisos}
            alVolver={() => ir('lista')}
            alEditar={(id) => ir('editar', id)}
            mostrarAviso={mostrarAviso}
          />
        ) : vista.nombre === 'crear' || vista.nombre === 'editar' ? (
          <FormularioProducto
            key={vista.id || 'nuevo'}
            id={vista.id}
            alGuardar={productoGuardado}
            alCancelar={() => ir('lista')}
          />
        ) : (
          <ListaProductos
            permisos={usuario.permisos}
            alVer={(id) => ir('detalle', id)}
            alEditar={(id) => ir('editar', id)}
            alCrear={() => ir('crear')}
            mostrarAviso={mostrarAviso}
          />
        )}
      </main>
    </div>
  )
}

export default App
