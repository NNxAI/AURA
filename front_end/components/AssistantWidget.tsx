import React, { useState, useRef, useEffect } from 'react';
import { MessageSquare, X, Send, Cpu, AlertTriangle, Bell, Bot } from 'lucide-react';
import { ChatMessage } from '../types';

const AssistantWidget = () => {
  const [isOpen, setIsOpen] = useState(false);
  const [hasAlert, setHasAlert] = useState(false); // State for the notification badge
  const [messages, setMessages] = useState<ChatMessage[]>([
    { id: '0', sender: 'system', text: 'Hello! I am AURA, your maintenance assistant. System monitoring is active.', type: 'normal' }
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

  // Simulate an incoming CRITICAL WARNING after component mount
  useEffect(() => {
    const timer = setTimeout(() => {
      const warningMsg: ChatMessage = {
        id: 'critical-alert-sim',
        sender: 'system',
        text: 'CRITICAL ALERT: Ventilator C-07 is overheating. Immediate shutdown recommended.',
        type: 'warning',
        meta: 'Sensor threshold exceeded (>90°C)'
      };
      
      setMessages(prev => [...prev, warningMsg]);
      if (!isOpen) {
        setHasAlert(true); // Trigger the red dot
      }
    }, 3000); // 3 seconds delay

    return () => clearTimeout(timer);
  }, [isOpen]);

  const handleSendMessage = (e?: React.FormEvent) => {
    e?.preventDefault();
    if (!inputValue.trim()) return;

    const userText = inputValue.trim();
    const newMessage: ChatMessage = { id: Date.now().toString(), sender: 'user', text: userText, type: 'normal' };
    
    setMessages(prev => [...prev, newMessage]);
    setInputValue('');

    // Hardcoded Logic as per requirements
    setTimeout(() => {
      if (userText.toLowerCase().includes('risk') && userText.toLowerCase().includes('high')) {
        const response: ChatMessage = {
          id: (Date.now() + 1).toString(),
          sender: 'system',
          text: 'The temperature variability increased by 23% compared to normal. This pattern preceded 2 past breakdowns.',
          meta: 'Triggered by: Temp Deviation > Threshold',
          type: 'normal'
        };
        setMessages(prev => [...prev, response]);
      } else {
        const response: ChatMessage = {
          id: (Date.now() + 1).toString(),
          sender: 'system',
          text: 'I am currently focused on analyzing the high risk indicators. Try asking: "Why is today\'s risk high?"',
          type: 'normal'
        };
        setMessages(prev => [...prev, response]);
      }
    }, 800);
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
            <button onClick={toggleChat} className="text-white/80 hover:text-white transition-colors p-1 hover:bg-white/10 rounded-full">
              <X size={20} />
            </button>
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
                    <span className={`mt-1.5 px-2 py-0.5 text-[10px] font-bold rounded-full border inline-flex items-center gap-1 ${
                      isWarning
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
            h-14 w-14 md:h-16 md:w-16 
            rounded-full shadow-[0_8px_30px_rgb(0,0,0,0.4)]
            flex items-center justify-center 
            transition-all duration-300 
            hover:scale-110 active:scale-95
            ${hasAlert && !isOpen 
               ? 'bg-red-600 hover:bg-red-700 animate-pulse-slow' 
               : 'bg-ocp-green hover:bg-green-700'
            }
          `}
        >
          {isOpen ? (
            <X size={28} className="text-white" />
          ) : (
            <Bot size={32} className="text-white" />
          )}
        </button>
        
        {/* Tooltip/Label on hover */}
        {!isOpen && (
           <div className="absolute right-full top-1/2 -translate-y-1/2 mr-4 bg-white dark:bg-gray-800 px-3 py-1.5 rounded-lg shadow-lg text-sm font-bold text-gray-700 dark:text-white opacity-0 group-hover:opacity-100 transition-opacity whitespace-nowrap pointer-events-none">
             AI Assistant
             {/* Arrow */}
             <div className="absolute top-1/2 -right-1 -translate-y-1/2 w-2 h-2 bg-white dark:bg-gray-800 rotate-45"></div>
           </div>
        )}
      </div>
    </div>
  );
};

export default AssistantWidget;