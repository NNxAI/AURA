import React, { useState, useRef, useEffect } from 'react';
import { X, Send, AlertTriangle, Bell, RefreshCw } from 'lucide-react';
import { ChatMessage } from '../types';
import nnxaiLogo from '../assets/nnxai_logo.svg';

const AssistantWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [hasAlert, setHasAlert] = useState(false);
  const [showTooltip, setShowTooltip] = useState(true); // Always visible by default
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: '0',
      sender: 'system',
      text: `Bienvenue sur AURA Assistant!

Je suis votre assistant intelligent pour la maintenance prédictive. Je peux vous aider avec:

• Analyses des données du tableau de bord
• Explication des alertes et anomalies
• Statut en direct du système
• Recommandations de maintenance
• Disponibilité des techniciens

Comment puis-je vous assister aujourd'hui?`,
      type: 'normal'
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const toggleChat = () => {
    setIsOpen(!isOpen);
    setShowTooltip(!isOpen); // Keep tooltip visible unless chat is open
    if (!isOpen) {
      setHasAlert(false);
    }
  };

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(scrollToBottom, [messages]);

  const [isLoading, setIsLoading] = useState(false);

  const handleNewConversation = async () => {
    try {
      await fetch('http://localhost:8000/api/chat/clear/', {
        method: 'DELETE',
      });

      setMessages([
        {
          id: '0',
          sender: 'system',
          text: `Bienvenue sur AURA Assistant!

Je suis votre assistant intelligent pour la maintenance prédictive. Je peux vous aider avec:

• Analyses des données du tableau de bord
• Explication des alertes et anomalies
• Statut en direct du système
• Recommandations de maintenance
• Disponibilité des techniciens

Comment puis-je vous assister aujourd'hui?`,
          type: 'normal'
        }
      ]);
    } catch (error) {
      console.error('Failed to clear chat:', error);
      alert('Impossible de réinitialiser l\'historique. Réessayez.');
    }
  };

  const handleSendMessage = async (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!inputValue.trim() || isLoading) return;

    const userText = inputValue.trim();
    const newMessage: ChatMessage = { id: Date.now().toString(), sender: 'user', text: userText, type: 'normal' };

    setMessages(prev => [...prev, newMessage]);
    setInputValue('');
    setIsLoading(true);

    try {
      // Always use French for backend (offline-only mode)
      const response = await fetch('http://localhost:8000/api/chat/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: userText,
          language: 'fr'
        }),
      });

      if (!response.ok) throw new Error('Network response was not ok');

      const data = await response.json();

      const botMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        sender: 'system',
        text: data.response,
        type: 'normal'
      };
      setMessages(prev => [...prev, botMessage]);

    } catch (error) {
      console.error('Chat Error:', error);
      const errorMessage: ChatMessage = {
        id: (Date.now() + 1).toString(),
        sender: 'system',
        text: "⚠️ Erreur de connexion. Veuillez vérifier que le serveur est en cours d'exécution.",
        type: 'warning'
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed bottom-6 right-6 z-[60] flex flex-col items-end pointer-events-none font-sans">
      {/* Chat Window - Themed to Match Dashboard */}
      {isOpen && (
        <div className="bg-white dark:bg-ocp-cardDark shadow-xl rounded-lg w-[calc(100vw-2rem)] sm:w-[420px] h-[600px] mb-4 flex flex-col border border-gray-200 dark:border-gray-700 overflow-hidden transition-all animate-fade-in-up pointer-events-auto">
          
          {/* Header - NNXAI Pink/Purple Theme */}
          <div className="bg-gradient-to-r from-pink-600 to-purple-700 p-4 flex justify-between items-center shadow-sm">
            <div className="flex items-center gap-3">
              <div className="bg-white/20 p-1.5 rounded-lg">
                <img src={nnxaiLogo} alt="NNXAI" className="w-6 h-6" />
              </div>
              <div>
                <h3 className="text-white font-semibold text-sm">AURA Assistant</h3>
                <div className="flex items-center gap-1.5">
                  <span className="w-2 h-2 bg-pink-300 rounded-full animate-pulse"></span>
                  <span className="text-pink-100 text-xs font-medium">En ligne</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {messages.length > 1 && (
                <button
                  onClick={handleNewConversation}
                  className="text-white/80 hover:text-white transition-colors p-1.5 hover:bg-white/10 rounded-lg duration-200"
                  title="Nouvelle conversation"
                >
                  <RefreshCw size={16} strokeWidth={2} />
                </button>
              )}
              <button 
                onClick={toggleChat} 
                className="text-white/80 hover:text-white transition-colors p-1.5 hover:bg-white/10 rounded-lg duration-200"
              >
                <X size={18} strokeWidth={2} />
              </button>
            </div>
          </div>

          {/* Messages Area - Dashboard Theme */}
          <div className="flex-1 overflow-y-auto p-4 space-y-3 bg-gray-50 dark:bg-slate-900">
            {messages.map((msg) => {
              const isWarning = msg.type === 'warning';
              const isUser = msg.sender === 'user';

              return (
                <div key={msg.id} className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`}>
                  <div
                    className={`
                      max-w-[85%] px-4 py-2 rounded-lg text-sm leading-relaxed shadow-sm relative
                      ${isUser
                        ? 'bg-gradient-to-r from-pink-600 to-purple-700 text-white rounded-tr-sm'
                        : isWarning
                          ? 'bg-red-50 dark:bg-red-900/20 text-red-800 dark:text-red-200 border border-red-200 dark:border-red-800 rounded-tl-sm'
                          : 'bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-100 border border-gray-200 dark:border-gray-600 rounded-tl-sm'
                      }
                    `}
                  >
                    {isWarning && (
                      <div className="flex items-center gap-2 mb-2 pb-2 border-b border-red-200 dark:border-red-800">
                        <AlertTriangle size={14} className="text-red-600 dark:text-red-400" />
                        <span className="font-bold text-xs uppercase text-red-700 dark:text-red-400">Avertissement</span>
                      </div>
                    )}
                    
                    {/* Formatted text - support bullet points and bold */}
                    <div className="whitespace-pre-wrap text-pretty">
                      {msg.text.split('\n').map((line, idx) => (
                        <div key={idx}>
                          {line.startsWith('•') ? (
                            <div className="ml-2 my-1">{line}</div>
                          ) : line.includes('**') ? (
                            <div className={isUser ? 'font-semibold' : 'font-semibold text-gray-900 dark:text-gray-200'}>
                              {line.replace(/\*\*/g, '')}
                            </div>
                          ) : (
                            line
                          )}
                        </div>
                      ))}
                    </div>
                  </div>

                  <span className={`text-[10px] mt-1 ml-1 font-medium ${
                    isUser ? 'text-gray-400' : 'text-gray-500 dark:text-gray-400'
                  }`}>
                    {isUser ? 'Vous' : 'AURA'}
                  </span>
                </div>
              );
            })}
            {isLoading && (
              <div className="flex items-start">
                <div className="bg-white dark:bg-gray-700 p-3 rounded-lg rounded-tl-sm shadow-sm border border-gray-200 dark:border-gray-600">
                  <div className="flex gap-1">
                    <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                    <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                    <span className="w-2 h-2 bg-gray-400 rounded-full animate-bounce"></span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Area - NNXAI Theme */}
          <form onSubmit={handleSendMessage} className="p-3 bg-white dark:bg-ocp-cardDark border-t border-gray-200 dark:border-gray-700 flex gap-2 shadow-[0_-4px_6px_-1px_rgba(0,0,0,0.05)]">
            <input
              type="text"
              className="flex-1 bg-gray-100 dark:bg-gray-900 text-gray-800 dark:text-white rounded-lg px-4 py-2.5 text-sm focus:outline-none focus:ring-2 focus:ring-pink-600/50 transition-all border border-transparent focus:border-pink-600/30 placeholder-gray-500 dark:placeholder-gray-400"
              placeholder="Posez une question..."
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
            />
            <button
              type="submit"
              className="p-2.5 bg-gradient-to-r from-pink-600 to-purple-700 text-white rounded-lg hover:from-pink-700 hover:to-purple-800 transition-all hover:shadow-md active:scale-95 disabled:opacity-50 disabled:cursor-not-allowed shadow-sm"
              disabled={!inputValue.trim() || isLoading}
            >
              <Send size={16} strokeWidth={2} />
            </button>
          </form>
        </div>
      )}

      {/* Launcher Button - NNXAI Pink/Purple */}
      <div className="relative pointer-events-auto group">
        {!isOpen && (
          <div className="absolute inset-0 rounded-full bg-pink-600 opacity-40 animate-ping"></div>
        )}

        {hasAlert && !isOpen && (
          <div className="absolute -top-1 -right-1 z-20">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-5 w-5 bg-red-600 border-2 border-white items-center justify-center shadow-lg">
              <Bell size={10} className="text-white" fill="currentColor" />
            </span>
          </div>
        )}

        <button
          onClick={toggleChat}
          className={`
            h-16 w-16 md:h-20 md:w-20 
            rounded-full shadow-[0_12px_40px_rgba(233,30,140,0.5)]
            flex items-center justify-center 
            transition-all duration-300 
            hover:scale-110 active:scale-95
            ring-4 ring-pink-600/20 hover:ring-pink-600/40
            ${hasAlert && !isOpen
              ? 'bg-red-600 hover:bg-red-700 animate-pulse shadow-[0_12px_40px_rgba(220,38,38,0.6)] ring-red-600/30'
              : 'bg-gradient-to-br from-pink-600 to-purple-700 hover:from-pink-700 hover:to-purple-800'
            }
          `}
        >
          {isOpen ? (
            <X size={32} className="text-white" />
          ) : (
            <img src={nnxaiLogo} alt="NNXAI" className="w-10 h-10 md:w-12 md:h-12 drop-shadow-lg" />
          )}
        </button>

        {/* Persistent Tooltip - NNXAI Theme */}
        {!isOpen && showTooltip && (
          <div className="absolute right-full top-1/2 -translate-y-1/2 mr-4 bg-gradient-to-r from-pink-600 to-purple-700 px-3 py-2 rounded-lg shadow-xl text-xs font-semibold text-white opacity-100 transition-opacity whitespace-nowrap pointer-events-none">
            🧠 Assistant IA - Cliquez pour chatter!
            <div className="absolute top-1/2 -right-1 -translate-y-1/2 w-2 h-2 bg-pink-600 rotate-45"></div>
          </div>
        )}
      </div>
    </div>
  );
};

export default AssistantWidget;