import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, HashRouter } from 'react-router-dom'
import App from './App'
import './index.css'

// GitHub Pages cannot rewrite unknown URLs to index.html, so the Pages build sets VITE_HASH_ROUTER=true
// and uses #/ routes (refresh and deep links then work). Everywhere else the normal router is used.
const Router = import.meta.env.VITE_HASH_ROUTER === 'true' ? HashRouter : BrowserRouter

ReactDOM.createRoot(document.getElementById('root')).render(<React.StrictMode><Router><App /></Router></React.StrictMode>)
