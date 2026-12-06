import { useState } from 'react'
import APIServiceProductos from '../services/APIServiceProductos'

function Login({ alIngresar, aviso }) {
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [cargando, setCargando] = useState(false)

  async function ingresar(evento) {
    evento.preventDefault()
    setError('')
    setCargando(true)
    try {
      const usuario = await APIServiceProductos.iniciarSesion(username.trim(), password)
      alIngresar(usuario)
    } catch (falla) {
      setError(falla.message)
    } finally {
      setCargando(false)
    }
  }

  return (
    <main className="login">
      <form className="tarjeta login-tarjeta" onSubmit={ingresar}>
        <p className="eyebrow">SoundShop CL · API /api/v0/</p>
        <h1>Gestión de productos</h1>
        <p className="texto-suave">Ingresa con tu cuenta del panel para obtener un token JWT.</p>
        {aviso && <div className={`aviso aviso-${aviso.tipo}`} role="status">{aviso.texto}</div>}
        {error && <div className="aviso aviso-error" role="alert">{error}</div>}
        <label htmlFor="username">Usuario</label>
        <input
          id="username"
          value={username}
          onChange={(e) => setUsername(e.target.value)}
          autoComplete="username"
          required
        />
        <label htmlFor="password">Contraseña</label>
        <input
          id="password"
          type="password"
          value={password}
          onChange={(e) => setPassword(e.target.value)}
          autoComplete="current-password"
          required
        />
        <button className="boton boton-primario" disabled={cargando}>
          {cargando ? 'Ingresando…' : 'Iniciar sesión'}
        </button>
      </form>
    </main>
  )
}

export default Login
