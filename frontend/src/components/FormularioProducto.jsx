import { useEffect, useState } from 'react'
import APIServiceProductos from '../services/APIServiceProductos'

const VACIO = {
  codigo: '',
  nombre: '',
  descripcion: '',
  precio: '',
  stock: '0',
  categoria: '',
  marca: '',
  proveedor: '',
  imagen: '',
  activo: true,
}

function CampoError({ errores }) {
  if (!errores) return null
  return <span className="error-campo">{[].concat(errores).join(' ')}</span>
}

function FormularioProducto({ id, alGuardar, alCancelar }) {
  const [datos, setDatos] = useState(VACIO)
  const [opciones, setOpciones] = useState({ categorias: [], marcas: [], proveedores: [] })
  const [errores, setErrores] = useState({})
  const [error, setError] = useState('')
  const [guardando, setGuardando] = useState(false)

  useEffect(() => {
    let activo = true
    const pedidos = [
      APIServiceProductos.categorias(),
      APIServiceProductos.marcas(),
      APIServiceProductos.proveedores(),
    ]
    if (id) pedidos.push(APIServiceProductos.consultar(id))
    Promise.all(pedidos)
      .then(([categorias, marcas, proveedores, producto]) => {
        if (!activo) return
        setOpciones({ categorias, marcas, proveedores })
        if (producto) {
          setDatos({
            codigo: producto.codigo,
            nombre: producto.nombre,
            descripcion: producto.descripcion,
            precio: String(producto.precio),
            stock: String(producto.stock),
            categoria: String(producto.categoria),
            marca: String(producto.marca),
            proveedor: String(producto.proveedor),
            imagen: producto.imagen,
            activo: producto.activo,
          })
        }
      })
      .catch((falla) => {
        if (activo && falla.estado !== 401) setError(falla.message)
      })
    return () => {
      activo = false
    }
  }, [id])

  function cambiar(evento) {
    const { name, value, type, checked } = evento.target
    setDatos((anterior) => ({ ...anterior, [name]: type === 'checkbox' ? checked : value }))
  }

  async function guardar(evento) {
    evento.preventDefault()
    setErrores({})
    setError('')
    setGuardando(true)
    const producto = {
      ...datos,
      precio: datos.precio === '' ? null : Number(datos.precio),
      stock: datos.stock === '' ? null : Number(datos.stock),
      categoria: datos.categoria ? Number(datos.categoria) : null,
      marca: datos.marca ? Number(datos.marca) : null,
      proveedor: datos.proveedor ? Number(datos.proveedor) : null,
    }
    try {
      const guardado = id
        ? await APIServiceProductos.actualizar(id, producto)
        : await APIServiceProductos.crear(producto)
      alGuardar(guardado, Boolean(id))
    } catch (falla) {
      if (falla.estado === 401) return
      setError(falla.message)
      setErrores(falla.campos || {})
    } finally {
      setGuardando(false)
    }
  }

  return (
    <section>
      <header className="cabecera">
        <div>
          <p className="eyebrow">{id ? `PUT /api/v0/productos/${id}/` : 'POST /api/v0/productos/'}</p>
          <h1>{id ? 'Editar producto' : 'Nuevo producto'}</h1>
        </div>
      </header>
      {error && <div className="aviso aviso-error" role="alert">{error}</div>}
      <form className="tarjeta formulario" onSubmit={guardar} noValidate>
        <div className="campo">
          <label htmlFor="codigo">Código</label>
          <input id="codigo" name="codigo" value={datos.codigo} onChange={cambiar} maxLength="50" aria-invalid={Boolean(errores.codigo)} />
          <CampoError errores={errores.codigo} />
        </div>
        <div className="campo">
          <label htmlFor="nombre">Nombre</label>
          <input id="nombre" name="nombre" value={datos.nombre} onChange={cambiar} maxLength="150" aria-invalid={Boolean(errores.nombre)} />
          <CampoError errores={errores.nombre} />
        </div>
        <div className="campo campo-ancho">
          <label htmlFor="descripcion">Descripción</label>
          <textarea id="descripcion" name="descripcion" value={datos.descripcion} onChange={cambiar} maxLength="500" rows="3" aria-invalid={Boolean(errores.descripcion)} />
          <CampoError errores={errores.descripcion} />
        </div>
        <div className="campo">
          <label htmlFor="precio">Precio (CLP)</label>
          <input id="precio" name="precio" type="number" value={datos.precio} onChange={cambiar} aria-invalid={Boolean(errores.precio)} />
          <CampoError errores={errores.precio} />
        </div>
        <div className="campo">
          <label htmlFor="stock">Stock</label>
          <input id="stock" name="stock" type="number" value={datos.stock} onChange={cambiar} aria-invalid={Boolean(errores.stock)} />
          <CampoError errores={errores.stock} />
        </div>
        <div className="campo">
          <label htmlFor="categoria">Categoría</label>
          <select id="categoria" name="categoria" value={datos.categoria} onChange={cambiar} aria-invalid={Boolean(errores.categoria)}>
            <option value="">Selecciona una categoría</option>
            {opciones.categorias.map((c) => <option key={c.id} value={c.id}>{c.nombre}</option>)}
          </select>
          <CampoError errores={errores.categoria} />
        </div>
        <div className="campo">
          <label htmlFor="marca">Marca</label>
          <select id="marca" name="marca" value={datos.marca} onChange={cambiar} aria-invalid={Boolean(errores.marca)}>
            <option value="">Selecciona una marca</option>
            {opciones.marcas.map((m) => <option key={m.id} value={m.id}>{m.nombre}</option>)}
          </select>
          <CampoError errores={errores.marca} />
        </div>
        <div className="campo">
          <label htmlFor="proveedor">Proveedor</label>
          <select id="proveedor" name="proveedor" value={datos.proveedor} onChange={cambiar} aria-invalid={Boolean(errores.proveedor)}>
            <option value="">Selecciona un proveedor</option>
            {opciones.proveedores.map((p) => <option key={p.id} value={p.id}>{p.nombre}</option>)}
          </select>
          <CampoError errores={errores.proveedor} />
        </div>
        <div className="campo">
          <label htmlFor="imagen">Ruta de imagen</label>
          <input id="imagen" name="imagen" value={datos.imagen} onChange={cambiar} maxLength="200" placeholder="img/productos/archivo.webp" aria-invalid={Boolean(errores.imagen)} />
          <CampoError errores={errores.imagen} />
        </div>
        <label className="campo-check">
          <input type="checkbox" name="activo" checked={datos.activo} onChange={cambiar} />
          Producto activo
        </label>
        <div className="acciones-formulario">
          <button className="boton boton-primario" disabled={guardando}>
            {guardando ? 'Guardando…' : 'Guardar producto'}
          </button>
          <button type="button" className="boton" onClick={alCancelar}>Cancelar</button>
        </div>
      </form>
    </section>
  )
}

export default FormularioProducto
