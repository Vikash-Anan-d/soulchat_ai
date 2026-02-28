import React, { useState, useEffect, useRef } from 'react';
import { Send, User, Bot, Loader2, Info } from 'lucide-react';

function App() {
  const [messages, setMessages] = useState([
    { role: 'assistant', content: 'Hello! I am SoulChat, your AI companion. I am here to listen and support you. How are you feeling today?' }
  ]);
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [ws, setWs] = useState(null);
  const messagesEndRef = useRef(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  // Connect to WebSocket
  /*
  useEffect(() => {
    // We will uncomment this when backend is ready
    const websocket = new WebSocket('ws://localhost:8000/ws/user_123');
    
    websocket.onmessage = (event) => {
      setMessages(prev => [...prev, { role: 'assistant', content: event.data }]);
      setIsLoading(false);
    };

    setWs(websocket);

    return () => {
      websocket.close();
    };
  }, []);
  */

  const handleSend = async (e) => {
    e.preventDefault();
    if (!input.trim()) return;

    const userMessage = input.trim();
    setInput('');
    setMessages(prev => [...prev, { role: 'user', content: userMessage }]);
    setIsLoading(true);

    try {
      // Temporary REST fallback until WS is fully integrated
      const res = await fetch('http://localhost:8000/api/v1/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ user_id: 'user_123', message: userMessage })
      });
      const data = await res.json();

      setMessages(prev => [...prev, { role: 'assistant', content: data.response }]);
    } catch (error) {
      console.error("Error sending message:", error);
      setMessages(prev => [...prev, { role: 'assistant', content: "I'm sorry, I'm having trouble connecting to my servers right now." }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-neutral-50 font-sans text-neutral-800">
      {/* Sidebar for future navigation / history / analytics */}
      <aside className="w-64 bg-white border-r border-neutral-200 hidden md:flex flex-col">
        <div className="p-6">
          <h1 className="text-2xl font-bold bg-gradient-to-r from-teal-500 to-emerald-600 bg-clip-text text-transparent">
            SoulChat
          </h1>
          <p className="text-sm text-neutral-500 mt-2">Your AI Companion</p>
        </div>

        <div className="flex-1 px-4 py-2 space-y-2">
          <div className="text-xs font-semibold text-neutral-400 uppercase tracking-wider mb-4 px-2">Recent Sessions</div>
          {/* Mock session items */}
          <button className="w-full text-left px-3 py-2 rounded-lg bg-teal-50 text-teal-700 text-sm font-medium">
            Today's Check-in
          </button>
          <button className="w-full text-left px-3 py-2 rounded-lg hover:bg-neutral-100 text-neutral-600 text-sm">
            Weekend Anxiety
          </button>
        </div>

        <div className="p-4 mt-auto border-t border-neutral-200">
          <div className="bg-orange-50 rounded-lg p-3 flex items-start space-x-2">
            <Info className="w-4 h-4 text-orange-500 mt-0.5 flex-shrink-0" />
            <p className="text-xs text-orange-700 leading-tight">
              SoulChat is an AI companion, not a licensed therapist. For immediate crisis support, please contact emergency services.
            </p>
          </div>
        </div>
      </aside>

      {/* Main Chat Area */}
      <main className="flex-1 flex flex-col relative">
        {/* Header */}
        <header className="h-16 bg-white border-b border-neutral-200 flex items-center px-6 sticky top-0 z-10">
          <h2 className="text-lg font-semibold md:hidden">SoulChat</h2>
          <div className="ml-auto flex items-center space-x-2 text-sm text-neutral-500">
            <div className="w-2 h-2 rounded-full bg-emerald-500"></div>
            <span>System Online</span>
          </div>
        </header>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 md:p-6 space-y-6 bg-[url('https://grainy-gradients.vercel.app/noise.svg')] bg-opacity-5">
          {messages.map((message, index) => (
            <div
              key={index}
              className={`flex items-start max-w-3xl mx-auto ${message.role === 'user' ? 'justify-end' : 'justify-start'
                }`}
            >
              {message.role === 'assistant' && (
                <div className="w-8 h-8 rounded-full bg-teal-100 flex items-center justify-center mr-3 flex-shrink-0 border border-teal-200">
                  <Bot className="w-5 h-5 text-teal-600" />
                </div>
              )}

              <div
                className={`px-5 py-3.5 rounded-2xl shadow-sm max-w-[85%] leading-relaxed ${message.role === 'user'
                    ? 'bg-teal-600 text-white rounded-br-sm'
                    : 'bg-white border border-neutral-200 text-neutral-800 rounded-bl-sm'
                  }`}
              >
                {message.content}
              </div>

              {message.role === 'user' && (
                <div className="w-8 h-8 rounded-full bg-neutral-200 flex items-center justify-center ml-3 flex-shrink-0">
                  <User className="w-5 h-5 text-neutral-500" />
                </div>
              )}
            </div>
          ))}
          {isLoading && (
            <div className="flex items-start max-w-3xl mx-auto justify-start">
              <div className="w-8 h-8 rounded-full bg-teal-100 flex items-center justify-center mr-3 border border-teal-200">
                <Bot className="w-5 h-5 text-teal-600" />
              </div>
              <div className="px-5 py-3.5 rounded-2xl shadow-sm bg-white border border-neutral-200 rounded-bl-sm flex items-center space-x-2">
                <Loader2 className="w-4 h-4 text-teal-500 animate-spin" />
                <span className="text-sm text-neutral-500">Thinking...</span>
              </div>
            </div>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Input Area */}
        <div className="p-4 bg-white border-t border-neutral-200">
          <form
            onSubmit={handleSend}
            className="max-w-3xl mx-auto flex items-center space-x-2 relative"
          >
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Type your message here..."
              className="flex-1 px-4 py-3 bg-neutral-50 border border-neutral-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-teal-500 focus:border-transparent transition-all shadow-sm pr-12"
              disabled={isLoading}
            />
            <button
              type="submit"
              disabled={isLoading || !input.trim()}
              className="absolute right-2 p-2 bg-teal-500 hover:bg-teal-600 text-white rounded-lg transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
          <div className="text-center mt-2">
            <p className="text-xs text-neutral-400">SoulChat can make mistakes. Consider verifying important information.</p>
          </div>
        </div>
      </main>
    </div>
  );
}

export default App;
