import { useCallback, useEffect, useState } from 'react'
import APIServiceProductos from '../services/APIServiceProductos'
import { formatearPrecio } from '../formato'

function ListaProductos({ permisos, alVer, alEditar, alCrear, mostrarAviso }) {
  const [productos, setProductos] = useState([])
  const [busqueda, setBusqueda] = useState('')
  const [idBuscado, setIdBuscado] = useState('')
  const [cargando, setCargando] = useState(true)
  const [error, setError] = useState('')

  const cargar = useCallback(
    async (texto = '') => {
      setCargando(true)
      setError('')
      try {
        setProductos(await APIServiceProductos.listar(texto))
      } catch (falla) {
        if (falla.estado !== 401) setError(falla.message)
      } finally {
        setCargando(false)
      }
    },
    [],
  )

  useEffect(() => {
    cargar()
  }, [cargar])

  function buscar(evento) {
    evento.preventDefault()
    cargar(busqueda.trim())
  }

  function abrirPorId(evento) {
    evento.preventDefault()
    if (idBuscado.trim()) alVer(idBuscado.trim())
  }

  async function eliminar(producto) {
    if (!window.confirm(`¿Eliminar "${producto.nombre}"? Esta acción no se puede deshacer.`)) return
    try {
      await APIServiceProductos.eliminar(producto.id)
      setProductos((lista) => lista.filter((p) => p.id !== producto.id))
      mostrarAviso('exito', `Producto "${producto.nombre}" eliminado.`)
    } catch (falla) {
      if (falla.estado !== 401) mostrarAviso('error', falla.message)
    }
  }

  return (
    <section>
      <header className="cabecera">
        <div>
          <p className="eyebrow">GET /api/v0/productos/</p>
          <h1>Productos</h1>
          <p className="texto-suave">{productos.length} producto{productos.length === 1 ? '' : 's'} registrados en Django.</p>
        </div>
        {permisos.crear && (
          <button className="boton boton-primario" onClick={alCrear}>+ Nuevo producto</button>
        )}
      </header>

      <div className="barra">
        <form className="fila" onSubmit={buscar}>
          <label className="oculto" htmlFor="busqueda">Buscar por nombre o código</label>
          <input
            id="busqueda"
            placeholder="Buscar por nombre o código"
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
          />
          <button className="boton">Buscar</button>
          {busqueda && (
            <button type="button" className="boton" onClick={() => { setBusqueda(''); cargar() }}>
              Limpiar
            </button>
          )}
        </form>
        <form className="fila" onSubmit={abrirPorId}>
          <label className="oculto" htmlFor="id-buscado">Consultar por ID</label>
          <input
            id="id-buscado"
            type="number"
            min="1"
            placeholder="ID"
            value={idBuscado}
            onChange={(e) => setIdBuscado(e.target.value)}
          />
          <button className="boton">Consultar ID</button>
        </form>
      </div>

      {error && <div className="aviso aviso-error" role="alert">{error}</div>}
      {cargando ? (
        <p className="texto-suave">Cargando productos…</p>
      ) : (
        <div className="tabla-contenedor">
          <table>
            <thead>
              <tr>
                <th>ID</th>
                <th>Código</th>
                <th>Nombre</th>
                <th>Categoría</th>
                <th>Precio</th>
                <th>Stock</th>
                <th>Estado</th>
                <th>Acciones</th>
              </tr>
            </thead>
            <tbody>
              {productos.map((producto) => (
                <tr key={producto.id}>
                  <td>{producto.id}</td>
                  <td>{producto.codigo}</td>
                  <td>
                    {producto.nombre}
                    <small>{producto.marca_nombre}</small>
                  </td>
                  <td>{producto.categoria_nombre}</td>
                  <td className="numero">{formatearPrecio(producto.precio)}</td>
                  <td className="numero">
                    <span className={`etiqueta ${producto.stock === 0 ? 'etiqueta-alerta' : producto.stock < 5 ? 'etiqueta-aviso' : ''}`}>
                      {producto.stock}
                    </span>
                  </td>
                  <td>{producto.activo ? 'Activo' : 'Desactivado'}</td>
                  <td className="acciones">
                    <button className="enlace" onClick={() => alVer(producto.id)}>Ver</button>
                    {permisos.editar && (
                      <button className="enlace" onClick={() => alEditar(producto.id)}>Editar</button>
                    )}
                    {permisos.eliminar && (
                      <button className="enlace enlace-peligro" onClick={() => eliminar(producto)}>Eliminar</button>
                    )}
                  </td>
                </tr>
              ))}
              {productos.length === 0 && (
                <tr>
                  <td colSpan="8" className="vacio">No hay productos para mostrar.</td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      )}
    </section>
  )
}

export default ListaProductos
