import { useState, useRef, useEffect } from 'react'
import { Link } from 'react-router-dom'
import { ArrowLeft, Camera, CameraOff, RotateCcw, User, Save, Lock, Mail } from 'lucide-react'
import { voterAPI } from '../services/api'
import './Profile.css'

function Profile() {
  const [step, setStep] = useState('access') // 'access' | 'view' | 'edit' | 'recover'
  const [accessData, setAccessData] = useState({ email: '', password: '' })
  const [profile, setProfile] = useState(null)
  const [editData, setEditData] = useState({ name: '', gender: '', newPassword: '', confirmPassword: '' })

  // Recovery state
  const [recoveryStep, setRecoveryStep] = useState(1) // 1: Email, 2: Face, 3: New Password
  const [recoveryData, setRecoveryData] = useState({ email: '', newPassword: '', confirmPassword: '' })

  const [video, setVideo] = useState(false)
  const [stream, setStream] = useState(null)
  const [capturedImage, setCapturedImage] = useState(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState({ type: '', text: '' })

  const videoRef = useRef(null)
  const canvasRef = useRef(null)

  useEffect(() => {
    if (videoRef.current && stream) {
      videoRef.current.srcObject = stream
      videoRef.current.play().catch(() => setMessage({ type: 'error', text: 'Failed to start video.' }))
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
      setMessage({ type: 'error', text: 'Failed to access camera.' })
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
    if (videoRef.current && stream) setVideo(true)
  }

  const stopCamera = () => {
    if (stream) {
      stream.getTracks().forEach(track => track.stop())
      setStream(null)
    }
    setVideo(false)
  }

  const handleAccess = async (e) => {
    e.preventDefault()
    setLoading(true)
    setMessage({ type: '', text: '' })
    try {
      const response = await voterAPI.profileAccess(accessData.email, accessData.password)
      setProfile(response.data)
      setEditData({ name: response.data.name, gender: response.data.gender || '', newPassword: '', confirmPassword: '' })
      setStep('view')
    } catch (error) {
      setMessage({ type: 'error', text: error.response?.data?.detail || 'Invalid email or password.' })
    } finally {
      setLoading(false)
    }
  }

  const handleUpdate = async (e) => {
    e.preventDefault()
    if (editData.newPassword && editData.newPassword !== editData.confirmPassword) {
      setMessage({ type: 'error', text: 'Passwords do not match.' })
      return
    }
    setLoading(true)
    setMessage({ type: '', text: '' })
    try {
      const payload = {
        email: accessData.email,
        password: accessData.password,
        name: editData.name,
        gender: editData.gender || undefined,
      }
      if (editData.newPassword) payload.new_password = editData.newPassword
      if (capturedImage) payload.face_image = capturedImage.split(',')[1]
      await voterAPI.updateProfile(payload)
      setProfile(prev => ({ ...prev, name: editData.name, gender: editData.gender }))
      setStep('view')
      setMessage({ type: 'success', text: 'Profile updated successfully.' })
      setCapturedImage(null)
    } catch (error) {
      setMessage({ type: 'error', text: error.response?.data?.detail || 'Update failed.' })
    } finally {
      setLoading(false)
    }
  }

  const handleRecoverySubmit = async (e) => {
    e.preventDefault()
    if (recoveryStep === 1) {
      if (!recoveryData.email) return setMessage({ type: 'error', text: 'Please enter your email.' })
      setRecoveryStep(2)
      setMessage({ type: '', text: '' })
      return
    }
    if (recoveryStep === 2) {
      if (!capturedImage) return setMessage({ type: 'error', text: 'Please capture your face.' })
      setRecoveryStep(3)
      stopCamera()
      setMessage({ type: '', text: '' })
      return
    }

    // Step 3: Specific Submit logic
    if (recoveryData.newPassword !== recoveryData.confirmPassword) {
      setMessage({ type: 'error', text: 'Passwords do not match.' })
      return
    }

    setLoading(true)
    try {
      await voterAPI.resetPasswordFace({
        email: recoveryData.email,
        face_image: capturedImage.split(',')[1],
        new_password: recoveryData.newPassword
      })
      setMessage({ type: 'success', text: 'Password reset successfully! Please login.' })
      setTimeout(() => {
        setStep('access')
        setRecoveryStep(1)
        setCapturedImage(null)
        setRecoveryData({ email: '', newPassword: '', confirmPassword: '' })
        setMessage({ type: '', text: '' })
      }, 3000)
    } catch (error) {
      setMessage({ type: 'error', text: error.response?.data?.detail || 'Recovery failed.' })
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="profile-page">
      <div className="animated-background"></div>
      <div className="container">
        <Link to="/" className="go-back-btn">
          <ArrowLeft size={18} /> Go Back to Home
        </Link>
        <div className="profile-section">
          <h2>Profile Management</h2>
          {step === 'access' && <p>Enter your registered email and password to access and manage your profile.</p>}
          {step === 'recover' && <p>Recover your password using secure facial recognition.</p>}

          {step === 'access' && (
            <form onSubmit={handleAccess} className="profile-form card glass-card">
              <div className="form-group">
                <label className="label">Email</label>
                <input
                  type="email"
                  className="input"
                  required
                  placeholder="your@email.com"
                  value={accessData.email}
                  onChange={(e) => setAccessData({ ...accessData, email: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="label">Password</label>
                <input
                  type="password"
                  className="input"
                  required
                  placeholder="Your password"
                  value={accessData.password}
                  onChange={(e) => setAccessData({ ...accessData, password: e.target.value })}
                />
              </div>

              <div className="form-options" style={{ display: 'flex', justifyContent: 'flex-end', marginBottom: '1rem' }}>
                <button
                  type="button"
                  className="forgot-password-link"
                  onClick={() => { setStep('recover'); setRecoveryStep(1); setMessage({ type: '', text: '' }); }}
                  style={{ background: 'none', border: 'none', color: 'var(--gold)', cursor: 'pointer', fontSize: '0.9rem', textDecoration: 'underline' }}
                >
                  Forgot Password?
                </button>
              </div>

              {message.text && <div className={`message ${message.type}`}>{message.text}</div>}
              <button type="submit" className="btn btn-primary" disabled={loading}>
                {loading ? <span className="loading"></span> : 'Access Profile'}
              </button>
            </form>
          )}

          {step === 'recover' && (
            <div className="profile-form card glass-card">
              <h3>Reset Password</h3>

              {/* Progress Steps */}
              <div className="recovery-progress" style={{ display: 'flex', justifyContent: 'space-between', marginBottom: '2rem', position: 'relative' }}>
                {[1, 2, 3].map(s => (
                  <div key={s} style={{
                    width: '30px',
                    height: '30px',
                    borderRadius: '50%',
                    background: recoveryStep >= s ? 'var(--gold)' : 'rgba(255,255,255,0.2)',
                    color: recoveryStep >= s ? '#000' : '#fff',
                    display: 'flex',
                    alignItems: 'center',
                    justifyContent: 'center',
                    fontWeight: 'bold',
                    zIndex: 2
                  }}>
                    {s}
                  </div>
                ))}
                <div style={{
                  position: 'absolute',
                  top: '50%',
                  left: '10%',
                  right: '10%',
                  height: '2px',
                  background: 'rgba(255,255,255,0.1)',
                  transform: 'translateY(-50%)',
                  zIndex: 1
                }}></div>
              </div>

              <form onSubmit={handleRecoverySubmit}>
                {recoveryStep === 1 && (
                  <div className="form-group">
                    <label className="label"><Mail size={16} /> Enter Your Email</label>
                    <input
                      type="email"
                      className="input"
                      required
                      placeholder="registered@email.com"
                      value={recoveryData.email}
                      onChange={(e) => setRecoveryData({ ...recoveryData, email: e.target.value })}
                    />
                  </div>
                )}

                {recoveryStep === 2 && (
                  <div className="form-group">
                    <label className="label"><User size={16} /> Verify Face</label>
                    <p style={{ fontSize: '0.9rem', color: 'var(--text-light)', marginBottom: '1rem' }}>
                      Please capture your photo to verify your identity.
                    </p>
                    <div className="camera-section">
                      {!video && !capturedImage && (
                        <button type="button" onClick={startCamera} className="btn btn-secondary" style={{ width: '100%' }}>
                          <Camera size={18} /> Start Camera
                        </button>
                      )}
                      {video && (
                        <>
                          <div className="video-container" style={{ marginBottom: '1rem', borderRadius: '8px', overflow: 'hidden' }}>
                            <video ref={videoRef} autoPlay playsInline muted className="camera-video" style={{ width: '100%' }}></video>
                          </div>
                          <button type="button" onClick={capturePhoto} className="btn btn-primary" style={{ width: '100%' }}>Capture</button>
                        </>
                      )}
                      {capturedImage && (
                        <div style={{ textAlign: 'center' }}>
                          <img src={capturedImage} alt="Captured" style={{ width: '100%', borderRadius: '8px', marginBottom: '1rem' }} />
                          <button type="button" onClick={retakePhoto} className="btn btn-secondary">Retake</button>
                        </div>
                      )}
                      <canvas ref={canvasRef} style={{ display: 'none' }}></canvas>
                    </div>
                  </div>
                )}

                {recoveryStep === 3 && (
                  <>
                    <div className="form-group">
                      <label className="label"><Lock size={16} /> New Password</label>
                      <input
                        type="password"
                        className="input"
                        required
                        placeholder="New strong password"
                        value={recoveryData.newPassword}
                        onChange={(e) => setRecoveryData({ ...recoveryData, newPassword: e.target.value })}
                      />
                    </div>
                    <div className="form-group">
                      <label className="label"><Lock size={16} /> Confirm Password</label>
                      <input
                        type="password"
                        className="input"
                        required
                        placeholder="Confirm password"
                        value={recoveryData.confirmPassword}
                        onChange={(e) => setRecoveryData({ ...recoveryData, confirmPassword: e.target.value })}
                      />
                    </div>
                  </>
                )}

                {message.text && <div className={`message ${message.type}`} style={{ margin: '1rem 0' }}>{message.text}</div>}

                <div className="form-actions" style={{ marginTop: '1.5rem', display: 'flex', gap: '1rem' }}>
                  <button type="button" onClick={() => { setStep('access'); setMessage({ type: '', text: '' }); }} className="btn btn-secondary">Cancel</button>
                  <button type="submit" className="btn btn-primary" disabled={loading}>
                    {loading ? <span className="loading"></span> : (recoveryStep === 3 ? 'Reset Password' : 'Next')}
                  </button>
                </div>
              </form>
            </div>
          )}

          {step === 'view' && profile && (
            <div className="profile-view card glass-card">
              <h3>Your Profile</h3>
              <div className="profile-details">
                <p><strong>Voter ID:</strong> {profile.voter_id}</p>
                <p><strong>Name:</strong> {profile.name}</p>
                <p><strong>Email:</strong> {profile.email}</p>
                <p><strong>Gender:</strong> {profile.gender || '—'}</p>
                <p><strong>Verification Status:</strong>
                  <span className={`status-badge ${profile.verification_status?.toLowerCase()}`}>
                    {profile.verification_status}
                  </span>
                </p>
                <p><strong>Voting Status:</strong> {profile.has_voted ? 'Voted' : 'Not Voted'}</p>
              </div>
              {message.text && <div className={`message ${message.type}`}>{message.text}</div>}
              <button onClick={() => setStep('edit')} className="btn btn-secondary">Edit Profile</button>
            </div>
          )}

          {step === 'edit' && profile && (
            <form onSubmit={handleUpdate} className="profile-form card glass-card">
              <h3>Edit Profile</h3>
              <div className="form-group">
                <label className="label">Full Name</label>
                <input
                  type="text"
                  className="input"
                  required
                  value={editData.name}
                  onChange={(e) => setEditData({ ...editData, name: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="label">Gender</label>
                <select
                  className="input"
                  value={editData.gender}
                  onChange={(e) => setEditData({ ...editData, gender: e.target.value })}
                >
                  <option value="">Select</option>
                  <option value="Male">Male</option>
                  <option value="Female">Female</option>
                  <option value="Other">Other</option>
                </select>
              </div>
              <div className="form-group">
                <label className="label">New Password (leave blank to keep current)</label>
                <input
                  type="password"
                  className="input"
                  placeholder="New password"
                  value={editData.newPassword}
                  onChange={(e) => setEditData({ ...editData, newPassword: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="label">Confirm New Password</label>
                <input
                  type="password"
                  className="input"
                  placeholder="Confirm new password"
                  value={editData.confirmPassword}
                  onChange={(e) => setEditData({ ...editData, confirmPassword: e.target.value })}
                />
              </div>
              <div className="form-group">
                <label className="label">Update Face Data</label>
                {!video && !capturedImage && (
                  <button type="button" onClick={startCamera} className="btn btn-secondary">
                    <Camera size={18} /> Capture New Photo
                  </button>
                )}
                {video && (
                  <>
                    <div className="video-container">
                      <video ref={videoRef} autoPlay playsInline muted className="camera-video"></video>
                    </div>
                    <button type="button" onClick={capturePhoto} className="btn btn-secondary">Capture</button>
                    <button type="button" onClick={stopCamera} className="btn btn-secondary">Stop</button>
                  </>
                )}
                {capturedImage && (
                  <div>
                    <img src={capturedImage} alt="New face" className="preview-face" />
                    <button type="button" onClick={retakePhoto} className="btn btn-secondary">Retake</button>
                  </div>
                )}
                <canvas ref={canvasRef} style={{ display: 'none' }}></canvas>
              </div>
              {message.text && <div className={`message ${message.type}`}>{message.text}</div>}
              <div className="form-actions">
                <button type="button" onClick={() => setStep('view')} className="btn btn-secondary">Cancel</button>
                <button type="submit" className="btn btn-primary" disabled={loading}>
                  {loading ? <span className="loading"></span> : <><Save size={18} /> Save Changes</>}
                </button>
              </div>
            </form>
          )}
        </div>
      </div>
    </div>
  )
}

export default Profile
