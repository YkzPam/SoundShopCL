import { useEffect, useState } from 'react'
import APIServiceProductos from '../services/APIServiceProductos'
import { formatearPrecio } from '../formato'

function DetalleProducto({ id, permisos, alVolver, alEditar, mostrarAviso }) {
  const [producto, setProducto] = useState(null)
  const [stock, setStock] = useState('')
  const [error, setError] = useState('')
  const [errorStock, setErrorStock] = useState('')

  useEffect(() => {
    let activo = true
    APIServiceProductos.consultar(id)
      .then((datos) => {
        if (!activo) return
        setProducto(datos)
        setStock(String(datos.stock))
      })
      .catch((falla) => {
        if (activo && falla.estado !== 401) setError(falla.message)
      })
    return () => {
      activo = false
    }
  }, [id])

  async function guardarStock(evento) {
    evento.preventDefault()
    setErrorStock('')
    try {
      const actualizado = await APIServiceProductos.actualizarParcial(id, { stock: Number(stock) })
      setProducto(actualizado)
      mostrarAviso('exito', `Stock actualizado a ${actualizado.stock} unidades (PATCH).`)
    } catch (falla) {
      if (falla.estado === 401) return
      setErrorStock(falla.campos?.stock?.join(' ') || falla.message)
    }
  }

  if (error) {
    return (
      <section>
        <div className="aviso aviso-error" role="alert">{error}</div>
        <button className="boton" onClick={alVolver}>Volver al listado</button>
      </section>
    )
  }

  if (!producto) return <p className="texto-suave">Cargando producto…</p>

  return (
    <section>
      <header className="cabecera">
        <div>
          <p className="eyebrow">GET /api/v0/productos/{producto.id}/</p>
          <h1>{producto.nombre}</h1>
          <p className="texto-suave">{producto.marca_nombre} · {producto.categoria_nombre}</p>
        </div>
        <div className="fila">
          {permisos.editar && (
            <button className="boton boton-primario" onClick={() => alEditar(producto.id)}>Editar</button>
          )}
          <button className="boton" onClick={alVolver}>Volver</button>
        </div>
      </header>

      <div className="tarjeta detalle">
        <dl>
          <dt>ID</dt>
          <dd>{producto.id}</dd>
          <dt>Código</dt>
          <dd>{producto.codigo}</dd>
          <dt>Precio</dt>
          <dd>{formatearPrecio(producto.precio)}</dd>
          <dt>Stock</dt>
          <dd>{producto.stock}</dd>
          <dt>Proveedor</dt>
          <dd>{producto.proveedor_nombre}</dd>
          <dt>Estado</dt>
          <dd>{producto.activo ? 'Activo' : 'Desactivado'}</dd>
          <dt>Imagen</dt>
          <dd>{producto.imagen || 'Sin imagen'}</dd>
          <dt>Descripción</dt>
          <dd>{producto.descripcion}</dd>
        </dl>
      </div>

      {permisos.editar && (
        <form className="tarjeta fila" onSubmit={guardarStock}>
          <label htmlFor="stock-rapido">Ajustar solo el stock</label>
          <input
            id="stock-rapido"
            type="number"
            min="0"
            value={stock}
            onChange={(e) => setStock(e.target.value)}
            aria-invalid={Boolean(errorStock)}
          />
          <button className="boton boton-primario">Guardar stock</button>
          {errorStock && <span className="error-campo">{errorStock}</span>}
        </form>
      )}
    </section>
  )
}

export default DetalleProducto
