import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';


const style = document.createElement('style');
style.textContent = `
  /* Custom Scrollbar */
  ::-webkit-scrollbar {
    width: 6px;
    height: 6px;
  }
  ::-webkit-scrollbar-track {
    background: transparent;
  }
  ::-webkit-scrollbar-thumb {
    background: #cbd5e1; /* slate-300 */
    border-radius: 3px;
  }
  ::-webkit-scrollbar-thumb:hover {
    background: #94a3b8; /* slate-400 */
  }
  .dark ::-webkit-scrollbar-thumb {
    background: #475569; /* slate-600 */
  }
  .dark ::-webkit-scrollbar-thumb:hover {
    background: #64748b; /* slate-500 */
  }
`;
document.head.appendChild(style);

const rootElement = document.getElementById('root');
if (!rootElement) {
  throw new Error("Could not find root element to mount to");
}

const root = ReactDOM.createRoot(rootElement);
root.render(
  <React.StrictMode>
    <App />
  </React.StrictMode>
);