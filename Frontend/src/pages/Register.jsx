import { useState, useRef, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { Camera, CameraOff, RotateCcw, User, ArrowLeft } from 'lucide-react'
import { voterAPI } from '../services/api'
import './Register.css'

function Register() {
  const [formData, setFormData] = useState({
    name: '',
    email: '',
    unit: '',
    gender: '',
    password: '',
    confirmPassword: '',
  })
  const [video, setVideo] = useState(false)
  const [stream, setStream] = useState(null)
  const [capturedImage, setCapturedImage] = useState(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState({ type: '', text: '' })
  const [generatedVoterId, setGeneratedVoterId] = useState(null)

  const videoRef = useRef(null)
  const canvasRef = useRef(null)

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream
      videoRef.current.play().catch(() => setMessage({ type: 'error', text: 'Failed to start video stream.' }))
    }
  }, [stream])

  useEffect(() => {
    return () => {
      if (stream) stream.getTracks().forEach(track => track.stop())
    }
  }, [stream])

  const startCamera = async () => {
    try {
      if (stream) stream.getTracks().forEach(track => track.stop())
      const mediaStream = await navigator.mediaDevices.getUserMedia({
        video: { width: { ideal: 640 }, height: { ideal: 480 }, facingMode: 'user' }
      })
      setStream(mediaStream)
      setVideo(true)
    } catch (error) {
      setMessage({ type: 'error', text: 'Failed to access camera. Please allow camera permissions.' })
      setVideo(false)
    }
  }

  const capturePhoto = () => {
    if (videoRef.current && canvasRef.current) {
      const canvas = canvasRef.current
      const vid = videoRef.current
      canvas.width = vid.videoWidth
      canvas.height = vid.videoHeight
      canvas.getContext('2d').drawImage(vid, 0, 0)
      setCapturedImage(canvas.toDataURL('image/jpeg'))
      setVideo(false)
    }
  }

  const retakePhoto = () => {
    setCapturedImage(null)
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream
      setVideo(true)
    }
  }

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop())
      setStream(null)
    }
    setVideo(false)
  }

  const handleSubmit = async (e) => {
    e.preventDefault()
    if (!capturedImage) {
      setMessage({ type: 'error', text: 'Please capture your photo first.' })
      return
    }
    if (formData.password !== formData.confirmPassword) {
      setMessage({ type: 'error', text: 'Passwords do not match.' })
      return
    }
    if (formData.password.length < 6) {
      setMessage({ type: 'error', text: 'Password must be at least 6 characters.' })
      return
    }

    setLoading(true)
    setMessage({ type: '', text: '' })

    try {
      const base64Image = capturedImage.split(',')[1]
      const response = await voterAPI.register({
        name: formData.name,
        email: formData.email,
        gender: formData.gender || undefined,
        password: formData.password,
        face_image: base64Image,
        unit: formData.unit,
      })

      setGeneratedVoterId(response.data.voter_id)
      setMessage({ type: 'success', text: `${response.data.message} Your Voter ID: ${response.data.voter_id}. Please save it securely.` })
      setFormData({ name: '', email: '', gender: '', password: '', confirmPassword: '' })
      setCapturedImage(null)
      stopCamera()
    } catch (error) {
      const errorMsg = error.response?.data?.detail || error.message || 'Registration failed. Please try again.'
      setMessage({
        type: 'error',
        text: errorMsg
      })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="register-page">
      <div className="animated-background"></div>
      <div className="container">
        <Link to="/" className="go-back-btn">
          <ArrowLeft size={18} /> Go Back to Home
        </Link>
        <div className="form-section">
          <h2>Voter Registration</h2>
          <p>Register to participate in secure blockchain voting. Enter your details and capture your face for verification.</p>

          <form onSubmit={handleSubmit} className="voter-form card glass-card">
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="name" className="label">Full Name</label>
                <input
                  type="text"
                  id="name"
                  className="input"
                  required
                  placeholder="Enter your full name"
                  value={formData.name}
                  onChange={(e) => setFormData({ ...formData, name: e.target.value })}
                />
              </div>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="email" className="label">Email</label>
                <input
                  type="email"
                  id="email"
                  className="input"
                  required
                  placeholder="your@email.com"
                  value={formData.email}
                  onChange={(e) => setFormData({ ...formData, email: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label htmlFor="unit" className="label">Unit</label>
                <input
                  type="text"
                  id="unit"
                  className="input"
                  required
                  placeholder="Enter your unit"
                  value={formData.unit}
                  onChange={(e) => setFormData({ ...formData, unit: e.target.value })}
                />
              </div>
            </div>
            <div className="form-group">
              <label htmlFor="gender" className="label">Gender</label>
              <select
                id="gender"
                className="input"
                value={formData.gender}
                onChange={(e) => setFormData({ ...formData, gender: e.target.value })}
              >
                <option value="">Select gender</option>
                <option value="Male">Male</option>
                <option value="Female">Female</option>
                <option value="Other">Other</option>
              </select>
            </div>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="password" className="label">Password</label>
                <input
                  type="password"
                  id="password"
                  className="input"
                  required
                  placeholder="Min 6 characters"
                  value={formData.password}
                  onChange={(e) => setFormData({ ...formData, password: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label htmlFor="confirmPassword" className="label">Confirm Password</label>
                <input
                  type="password"
                  id="confirmPassword"
                  className="input"
                  required
                  placeholder="Re-enter password"
                  value={formData.confirmPassword}
                  onChange={(e) => setFormData({ ...formData, confirmPassword: e.target.value })}
                />
              </div>
            </div>

            <div className="form-group">
              <label className="label">Face Capture</label>
              <p className="hint">Capture a clear photo of your face for identity verification.</p>
              <div className="camera-section">
                {!video && !capturedImage && (
                  <div className="camera-placeholder">
                    <User className="placeholder-icon" size={48} />
                    <p>Click "Start Camera" to begin</p>
                  </div>
                )}
                {video && (
                  <div className="video-container">
                    <video ref={videoRef} autoPlay playsInline muted className="camera-video"></video>
                  </div>
                )}
                {capturedImage && (
                  <div className="captured-image">
                    <img src={capturedImage} alt="Captured" />
                  </div>
                )}
                <canvas ref={canvasRef} style={{ display: 'none' }}></canvas>
              </div>
              <div className="camera-controls">
                {!video && !capturedImage && (
                  <button type="button" onClick={startCamera} className="btn btn-secondary">
                    <Camera size={18} /> Start Camera
                  </button>
                )}
                {video && (
                  <>
                    <button type="button" onClick={capturePhoto} className="btn btn-secondary">
                      <Camera size={18} /> Capture Photo
                    </button>
                    <button type="button" onClick={stopCamera} className="btn btn-secondary">
                      <CameraOff size={18} /> Stop Camera
                    </button>
                  </>
                )}
                {capturedImage && (
                  <button type="button" onClick={retakePhoto} className="btn btn-secondary">
                    <RotateCcw size={18} /> Retake Photo
                  </button>
                )}
              </div>
            </div>

            {message.text && (
              <div className={`message ${message.type}`}>
                {message.text}
              </div>
            )}

            <button
              type="submit"
              className="btn btn-primary"
              style={{ width: '100%', fontSize: '1.05rem', padding: '1rem' }}
              disabled={loading}
            >
              {loading ? <span className="loading"></span> : 'Register Now'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}

export default Register
