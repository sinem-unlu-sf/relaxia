'use client'

import { useState, useEffect } from 'react'
import styles from './page.module.css'

export default function Home() {
  const [settings, setSettings] = useState({
    fontFamily: 'OpenDyslexic',
    fontSize: 18,
    lineSpacing: 1.5,
    letterSpacing: 0.12,
    textColor: '#000000',
    backgroundColor: '#FFFACD',
  })

  const [status, setStatus] = useState('')
  const [serverStatus, setServerStatus] = useState<'checking' | 'connected' | 'disconnected'>('checking')

  // Check if Frame server is running
  useEffect(() => {
    const checkServer = async () => {
      try {
        const response = await fetch('http://localhost:5001/status')
        if (response.ok) {
          setServerStatus('connected')
        } else {
          setServerStatus('disconnected')
        }
      } catch {
        setServerStatus('disconnected')
      }
    }
    
    checkServer()
    const interval = setInterval(checkServer, 5000)
    return () => clearInterval(interval)
  }, [])

  const handleChange = (key: string, value: string | number) => {
    setSettings(prev => ({ ...prev, [key]: value }))
  }

  const sendToFrame = async () => {
    setStatus('📸 Capturing text with Frame...')
    try {
      // First save settings
      await fetch('/api/settings', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings),
      })
      
      // Then trigger Frame capture - connects to local Frame server
      const response = await fetch('http://localhost:5001/capture', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(settings),
      })
      
      if (response.ok) {
        const data = await response.json()
        setStatus(`✓ ${data.message || 'Text displayed on Frame!'}`)
      } else {
        const error = await response.json()
        setStatus(`✗ ${error.error || 'Failed to process'}`)
      }
    } catch (error) {
      setStatus('✗ Frame not connected. Make sure Frame app is running!')
      console.error('Frame connection error:', error)
    }
    
    setTimeout(() => setStatus(''), 5000)
  }

  return (
    <main className={styles.main}>
      <div className={styles.container}>
        <h1 className={styles.title}>Relaxia AR Text Reader</h1>
        <p className={styles.subtitle}>Configure your reading preferences</p>
        
        {/* Instructions */}
        <div className={styles.instructions}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.5rem' }}>
            <span style={{ fontSize: '1.2rem' }}>
              {serverStatus === 'checking' ? '⏳' : serverStatus === 'connected' ? '✅' : '❌'}
            </span>
            <strong>
              {serverStatus === 'checking' ? 'Checking server...' : 
               serverStatus === 'connected' ? 'Frame server connected' : 
               'Frame server not running'}
            </strong>
          </div>
          {serverStatus === 'disconnected' && (
            <p style={{ color: '#d32f2f', fontSize: '0.85rem' }}>
              Run <code>cd frame && ./start.sh</code> in terminal first
            </p>
          )}
          <p>📸 <strong>Usage:</strong> Point Frame at text, then click "Send to Frame"</p>
        </div>

        <div className={styles.controls}>
          {/* Font Family */}
          <div className={styles.control}>
            <label htmlFor="fontFamily">Font Family</label>
            <select
              id="fontFamily"
              value={settings.fontFamily}
              onChange={(e) => handleChange('fontFamily', e.target.value)}
            >
              <option value="OpenDyslexic">OpenDyslexic</option>
              <option value="Arial">Arial</option>
              <option value="Comic Sans MS">Comic Sans MS</option>
              <option value="Verdana">Verdana</option>
              <option value="Tahoma">Tahoma</option>
              <option value="Trebuchet MS">Trebuchet MS</option>
            </select>
          </div>

          {/* Font Size */}
          <div className={styles.control}>
            <label htmlFor="fontSize">
              Font Size: {settings.fontSize}px
            </label>
            <input
              type="range"
              id="fontSize"
              min="12"
              max="32"
              value={settings.fontSize}
              onChange={(e) => handleChange('fontSize', parseInt(e.target.value))}
            />
          </div>

          {/* Line Spacing */}
          <div className={styles.control}>
            <label htmlFor="lineSpacing">
              Line Spacing: {settings.lineSpacing}
            </label>
            <input
              type="range"
              id="lineSpacing"
              min="1"
              max="3"
              step="0.1"
              value={settings.lineSpacing}
              onChange={(e) => handleChange('lineSpacing', parseFloat(e.target.value))}
            />
          </div>

          {/* Letter Spacing */}
          <div className={styles.control}>
            <label htmlFor="letterSpacing">
              Letter Spacing: {settings.letterSpacing}em
            </label>
            <input
              type="range"
              id="letterSpacing"
              min="0"
              max="0.5"
              step="0.01"
              value={settings.letterSpacing}
              onChange={(e) => handleChange('letterSpacing', parseFloat(e.target.value))}
            />
          </div>

          {/* Text Color */}
          <div className={styles.control}>
            <label htmlFor="textColor">Text Color</label>
            <select
              id="textColor"
              value={settings.textColor}
              onChange={(e) => handleChange('textColor', e.target.value)}
            >
              <option value="#FFFFFF">White</option>
              <option value="#FFD700">Yellow</option>
              <option value="#00FF00">Green</option>
              <option value="#FFA500">Orange</option>
              <option value="#FF0000">Red</option>
            </select>
          </div>

          {/* Background Color */}
          <div className={styles.control}>
            <label htmlFor="backgroundColor">Background Color</label>
            <select
              id="backgroundColor"
              value={settings.backgroundColor}
              onChange={(e) => handleChange('backgroundColor', e.target.value)}
            >
              <option value="#000000">Black</option>
              <option value="#FFFFFF">White</option>
              <option value="#FFD700">Yellow</option>
              <option value="#00FF00">Green</option>
              <option value="#FFA500">Orange</option>
              <option value="#FF0000">Red</option>
            </select>
          </div>
        </div>

        {/* Preview */}
        <div className={styles.preview}>
          <h3>Preview</h3>
          <div
            className={styles.previewText}
            style={{
              fontFamily: settings.fontFamily,
              fontSize: `${settings.fontSize}px`,
              lineHeight: settings.lineSpacing,
              letterSpacing: `${settings.letterSpacing}em`,
              color: settings.textColor,
              backgroundColor: settings.backgroundColor,
            }}
          >
            The quick brown fox jumps over the lazy dog. This is how your text will appear on the Frame AR glasses.
          </div>
        </div>

        <button className={styles.button} onClick={sendToFrame}>
          Send to Frame
        </button>

        {status && <div className={styles.status}>{status}</div>}
      </div>
    </main>
  )
}
