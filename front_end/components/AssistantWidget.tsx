import React, { useState, useRef, useEffect } from 'react';
import { MessageSquare, X, Send, Cpu, AlertTriangle, Bell, Bot } from 'lucide-react';
import { ChatMessage } from '../types';

const AssistantWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [hasAlert, setHasAlert] = useState(false); // State for the notification badge
  const [showTooltip, setShowTooltip] = useState(false); // State for custom tooltip
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      id: '0',
      sender: 'system',
      text: 'Hello! I am AURA, your intelligent maintenance assistant. I can help you analyze dashboard data, explain alerts, and provide system status updates. How can I assist you today?',
      type: 'normal'
    }
  ]);
  const [inputValue, setInputValue] = useState('');
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const toggleChat = () => {
    setIsOpen(!isOpen);
    if (!isOpen) {
      setHasAlert(false); // Clear alert badge when opening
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
          text: 'Hello! I am AURA, your intelligent maintenance assistant. I can help you analyze dashboard data, explain alerts, and provide system status updates. How can I assist you today?',
          type: 'normal'
        }
      ]);
    } catch (error) {
      console.error('Failed to clear chat:', error);
      alert('Failed to clear chat history. Please try again.');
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
      // Detect language (simple heuristic)
      const isFrench = /[éèàçùêîôûëïü]/.test(userText) ||
        /\b(bonjour|salut|comment|pourquoi|est-ce|que)\b/i.test(userText);
      const lang = isFrench ? 'fr' : 'en';

      const response = await fetch('http://localhost:8000/api/chat/', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          message: userText,
          language: lang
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
        text: "⚠️ Connection error. Please ensure the backend is running.",
        type: 'warning'
      };
      setMessages(prev => [...prev, errorMessage]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="fixed bottom-6 right-6 z-[60] flex flex-col items-end pointer-events-none font-sans">
      {/* Chat Window */}
      {isOpen && (
        <div className="bg-white dark:bg-ocp-cardDark shadow-2xl rounded-2xl w-[calc(100vw-2rem)] sm:w-96 h-[500px] mb-4 flex flex-col border border-gray-200 dark:border-gray-600 overflow-hidden transition-all animate-fade-in-up pointer-events-auto ring-1 ring-black/5">
          {/* Header */}
          <div className="bg-gradient-to-r from-ocp-green to-green-700 p-4 flex justify-between items-center shadow-md">
            <div className="flex items-center gap-3">
              <div className="bg-white/20 p-1.5 rounded-lg">
                <Bot className="text-white" size={20} />
              </div>
              <div>
                <h3 className="text-white font-bold text-sm">Maintenance Assistant</h3>
                <div className="flex items-center gap-1.5">
                  <span className="w-2 h-2 bg-green-400 rounded-full animate-pulse"></span>
                  <span className="text-green-100 text-xs">Online</span>
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {messages.length > 1 && (
                <div className="relative">
                  <button
                    onClick={handleNewConversation}
                    onMouseEnter={() => setShowTooltip(true)}
                    onMouseLeave={() => setShowTooltip(false)}
                    className="text-white/80 hover:text-white transition-colors p-1.5 hover:bg-white/10 rounded-full"
                  >
                    <svg className="w-4 h-4" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                      <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M4 4v5h.582m15.356 2A8.001 8.001 0 004.582 9m0 0H9m11 11v-5h-.581m0 0a8.003 8.003 0 01-15.357-2m15.357 2H15" />
                    </svg>
                  </button>
                  {showTooltip && (
                    <div className="absolute top-full right-0 mt-2 px-3 py-1.5 bg-gray-900 text-white text-xs rounded-lg shadow-xl z-50 animate-fade-in whitespace-nowrap">
                      Start New Conversation
                    </div>
                  )}
                </div>
              )}
              <button onClick={toggleChat} className="text-white/80 hover:text-white transition-colors p-1 hover:bg-white/10 rounded-full">
                <X size={20} />
              </button>
            </div>
          </div>

          {/* Messages Area */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4 bg-gray-50 dark:bg-[#15192b]">
            {messages.map((msg) => {
              const isWarning = msg.type === 'warning';
              const isUser = msg.sender === 'user';

              return (
                <div key={msg.id} className={`flex flex-col ${isUser ? 'items-end' : 'items-start'}`}>
                  <div
                    className={`
                      max-w-[85%] p-3 rounded-2xl text-sm shadow-sm relative
                      ${isUser
                        ? 'bg-ocp-green text-white rounded-tr-sm'
                        : isWarning
                          ? 'bg-red-50 dark:bg-red-900/20 text-red-800 dark:text-red-200 border border-red-200 dark:border-red-800 rounded-tl-sm' // Warning Style
                          : 'bg-white dark:bg-gray-700 text-gray-800 dark:text-gray-200 border border-gray-200 dark:border-gray-600 rounded-tl-sm' // Normal System Style
                      }
                    `}
                  >
                    {isWarning && (
                      <div className="flex items-center gap-2 mb-2 pb-2 border-b border-red-200 dark:border-red-800">
                        <AlertTriangle size={14} className="text-red-600 dark:text-red-400" />
                        <span className="font-bold text-xs uppercase text-red-700 dark:text-red-400">System Warning</span>
                      </div>
                    )}

                    <p className="leading-relaxed">{msg.text}</p>
                  </div>

                  {msg.meta && (
                    <span className={`mt-1.5 px-2 py-0.5 text-[10px] font-bold rounded-full border inline-flex items-center gap-1 ${isWarning
                      ? 'bg-red-100 dark:bg-red-900/40 text-red-700 dark:text-red-300 border-red-200 dark:border-red-800'
                      : 'bg-ocp-gold/10 text-ocp-gold border-ocp-gold/20'
                      }`}>
                      {isWarning ? <AlertTriangle size={8} /> : <Cpu size={8} />}
                      {msg.meta}
                    </span>
                  )}

                  <span className="text-[10px] text-gray-400 mt-1 ml-1">
                    {isUser ? 'You' : 'AURA AI'}
                  </span>
                </div>
              );
            })}
            {isLoading && (
              <div className="flex items-start">
                <div className="bg-white dark:bg-gray-700 p-3 rounded-2xl rounded-tl-sm shadow-sm border border-gray-200 dark:border-gray-600">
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

          {/* Input Area */}
          <form onSubmit={handleSendMessage} className="p-3 bg-white dark:bg-ocp-cardDark border-t border-gray-200 dark:border-gray-700 flex gap-2 shadow-[0_-4px_6px_-1px_rgba(0,0,0,0.05)]">
            <input
              type="text"
              className="flex-1 bg-gray-100 dark:bg-gray-900 text-gray-800 dark:text-white rounded-xl px-4 py-3 text-sm focus:outline-none focus:ring-2 focus:ring-ocp-green/50 transition-all border border-transparent focus:border-ocp-green/30"
              placeholder="Ask about risks..."
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
            />
            <button
              type="submit"
              className="p-3 bg-ocp-green text-white rounded-xl hover:bg-green-700 transition-all hover:shadow-lg active:scale-95 disabled:opacity-50 disabled:cursor-not-allowed"
              disabled={!inputValue.trim()}
            >
              <Send size={18} />
            </button>
          </form>
        </div>
      )}

      {/* Launcher Button - "Make it Pop" */}
      <div className="relative pointer-events-auto group">
        {/* Pulsing glow effect */}
        {!isOpen && (
          <div className="absolute inset-0 rounded-full bg-ocp-green opacity-40 animate-ping"></div>
        )}
        {/* Notification Badge (Red Dot) */}
        {hasAlert && !isOpen && (
          <div className="absolute -top-1 -right-1 z-20">
            <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-red-400 opacity-75"></span>
            <span className="relative inline-flex rounded-full h-5 w-5 bg-red-600 border-2 border-white items-center justify-center">
              <Bell size={10} className="text-white" fill="currentColor" />
            </span>
          </div>
        )}

        <button
          onClick={toggleChat}
          className={`
            h-16 w-16 md:h-20 md:w-20 
            rounded-full shadow-[0_12px_40px_rgba(5,150,105,0.5)]
            flex items-center justify-center 
            transition-all duration-300 
            hover:scale-110 active:scale-95
            ring-4 ring-ocp-green/20 hover:ring-ocp-green/40
            ${hasAlert && !isOpen
              ? 'bg-red-600 hover:bg-red-700 animate-pulse-slow shadow-[0_12px_40px_rgba(220,38,38,0.6)] ring-red-600/30'
              : 'bg-gradient-to-br from-ocp-green to-green-600 hover:from-green-600 hover:to-green-700'
            }
          `}
        >
          {isOpen ? (
            <X size={32} className="text-white" />
          ) : (
            <Bot size={36} className="text-white drop-shadow-lg" />
          )}
        </button>

        {/* Tooltip/Label on hover */}
        {!isOpen && (
          <div className="absolute right-full top-1/2 -translate-y-1/2 mr-4 bg-ocp-green px-4 py-2 rounded-lg shadow-xl text-sm font-bold text-white opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none">
            💬 AI Assistant - Click to Chat!
            {/* Arrow */}
            <div className="absolute top-1/2 -right-1 -translate-y-1/2 w-2 h-2 bg-ocp-green rotate-45"></div>
          </div>
        )}
      </div>
    </div>
  );
};

export default AssistantWidget;