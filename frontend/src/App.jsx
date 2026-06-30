import React, { useState, useEffect, useRef } from "react";
import {
  Play,
  Settings,
  MessageSquare,
  Folder,
  FileCode,
  Trash2,
  Plus,
  CheckCircle,
  AlertCircle,
  Terminal,
  FileText,
  Layers,
  Search,
  Code,
  Sparkles,
  ShieldAlert,
  ChevronRight,
  ChevronDown,
  Info,
  ExternalLink,
  RefreshCw,
  Cpu,
  FileBadge
} from "lucide-react";

const API_BASE = "http://localhost:8000/api";

export default function App() {
  // Navigation & Conversation State
  const [conversations, setConversations] = useState([]);
  const [activeConv, setActiveConv] = useState(null);
  const [messages, setMessages] = useState([]);
  const [files, setFiles] = useState([]);
  
  // App Panel Controls
  const [activeTab, setActiveTab] = useState("editor"); // 'editor', 'review', 'tests', 'docs'
  const [selectedFile, setSelectedFile] = useState(null);
  const [customPrompt, setCustomPrompt] = useState("");
  
  // Execution Sandbox State
  const [terminalOutput, setTerminalOutput] = useState("");
  const [terminalRunning, setTerminalRunning] = useState(false);
  
  // Settings State
  const [settings, setSettings] = useState({
    simulation_mode: true,
    openai_key: "",
    tavily_key: ""
  });
  const [showSettings, setShowSettings] = useState(false);
  
  // Agent Pipeline UI State
  const [isRunning, setIsRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState(null); // 'planner', 'research', 'generator', 'reviewer', 'testing', 'documentation', 'debugger'
  const [activeLogs, setActiveLogs] = useState([]);

  const messagesEndRef = useRef(null);

  // Fetch initial data
  useEffect(() => {
    fetchConversations();
    fetchSettings();
  }, []);

  // Scroll messages to bottom
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isRunning]);

  const fetchConversations = async () => {
    try {
      const res = await fetch(`${API_BASE}/conversations`);
      if (res.ok) {
        const data = await res.json();
        setConversations(data);
        if (data.length > 0 && !activeConv) {
          selectConversation(data[0].id);
        }
      }
    } catch (e) {
      console.error("Failed to load conversations", e);
    }
  };

  const fetchSettings = async () => {
    try {
      const res = await fetch(`${API_BASE}/settings`);
      if (res.ok) {
        const data = await res.json();
        setSettings(data);
      }
    } catch (e) {
      console.error("Failed to fetch settings", e);
    }
  };

  const selectConversation = async (id) => {
    setActiveConv(id);
    setSelectedFile(null);
    try {
      const msgRes = await fetch(`${API_BASE}/conversations/${id}/messages`);
      const fileRes = await fetch(`${API_BASE}/conversations/${id}/files`);
      
      if (msgRes.ok) setMessages(await msgRes.json());
      if (fileRes.ok) {
        const filesData = await fileRes.json();
        setFiles(filesData);
        if (filesData.length > 0) {
          setSelectedFile(filesData[0]);
        }
      }
    } catch (e) {
      console.error("Error loading conversation elements", e);
    }
  };

  const handleCreateConversation = async () => {
    try {
      const res = await fetch(`${API_BASE}/conversations`, { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        setConversations([data, ...conversations]);
        selectConversation(data.id);
      }
    } catch (e) {
      console.error("Error creating session", e);
    }
  };

  const handleDeleteConversation = async (id, e) => {
    e.stopPropagation();
    try {
      const res = await fetch(`${API_BASE}/conversations/${id}`, { method: "DELETE" });
      if (res.ok) {
        const filtered = conversations.filter(c => c.id !== id);
        setConversations(filtered);
        if (activeConv === id) {
          if (filtered.length > 0) selectConversation(filtered[0].id);
          else {
            setActiveConv(null);
            setMessages([]);
            setFiles([]);
            setSelectedFile(null);
          }
        }
      }
    } catch (e) {
      console.error("Error deleting session", e);
    }
  };

  const handleUpdateSettings = async (updates) => {
    const newSettings = { ...settings, ...updates };
    setSettings(newSettings);
    try {
      await fetch(`${API_BASE}/settings`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(newSettings)
      });
    } catch (e) {
      console.error("Error updating settings", e);
    }
  };

  // Run the Agent Orchestration Pipeline
  const runAssistantPipeline = async (promptText) => {
    if (!activeConv || !promptText.trim()) return;
    
    setIsRunning(true);
    setCurrentStep("planner");
    setActiveLogs([]);
    setCustomPrompt("");

    // optimistic UI append user message
    const tempUserMsg = { id: Date.now(), role: "user", content: promptText };
    setMessages(prev => [...prev, tempUserMsg]);

    try {
      const res = await fetch(`${API_BASE}/conversations/${activeConv}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ message: promptText })
      });
      
      if (res.ok) {
        const data = await res.json();
        
        // Update history logs and status
        setActiveLogs(data.logs || []);
        
        // Fetch files again
        const fileRes = await fetch(`${API_BASE}/conversations/${activeConv}/files`);
        if (fileRes.ok) {
          const filesData = await fileRes.json();
          setFiles(filesData);
          if (filesData.length > 0) {
            // Prefer showing README first, otherwise first source code file
            const readme = filesData.find(f => f.file_path === "README.md");
            setSelectedFile(readme || filesData[0]);
            if (readme) {
              setActiveTab("docs");
            } else {
              setActiveTab("editor");
            }
          }
        }
        
        // Refresh conversations list to update title
        fetchConversations();
        
        // Pull latest conversation messages
        const msgRes = await fetch(`${API_BASE}/conversations/${activeConv}/messages`);
        if (msgRes.ok) setMessages(await msgRes.json());
      } else {
        const err = await res.json();
        alert(`Pipeline failed: ${err.detail || "Unknown error"}`);
      }
    } catch (e) {
      console.error("Error running assistant pipeline", e);
    } finally {
      setIsRunning(false);
      setCurrentStep(null);
    }
  };

  // Run python code sandboxed on backend
  const handleRunCode = async () => {
    if (!selectedFile) return;
    setTerminalOutput("");
    setTerminalRunning(true);
    
    try {
      const res = await fetch(`${API_BASE}/sandbox/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code: selectedFile.content })
      });
      if (res.ok) {
        const data = await res.json();
        let out = `--- PROCESS EXITED WITH CODE ${data.exit_code} ---\n`;
        if (data.stdout) out += `[STDOUT]\n${data.stdout}\n`;
        if (data.stderr) out += `[STDERR]\n${data.stderr}\n`;
        setTerminalOutput(out);
      }
    } catch (e) {
      setTerminalOutput(`Terminal Execution Error: ${e.message}`);
    } finally {
      setTerminalRunning(false);
    }
  };

  // Get active assistant response's pipeline logs
  const lastAssistantMsg = [...messages].reverse().find(m => m.role === "assistant");
  const displayLogs = lastAssistantMsg?.agent_logs || activeLogs;

  // Active steps stepper indicator
  const stepsList = [
    { key: "planner", label: "Plan" },
    { key: "research", label: "Research" },
    { key: "generator", label: "Write Code" },
    { key: "reviewer", label: "Review" },
    { key: "testing", label: "Test" },
    { key: "documentation", label: "Docs" }
  ];

  // Helper to get active step index
  const getStepIndex = (step) => stepsList.findIndex(s => s.key === step);
  const runningIndex = currentStep ? getStepIndex(currentStep) : -1;

  // Extract documentation content
  const readmeFile = files.find(f => f.file_path === "README.md");
  
  // Extract Review outputs from logs
  const reviewLog = displayLogs?.find(l => l.agent === "Code Review Agent")?.output || {};
  const reviewScore = reviewLog.score || 0;
  const reviewIssues = reviewLog.issues || [];
  const reviewStrengths = reviewLog.strengths || [];

  // Extract unit test coverage/files from logs
  const testLog = displayLogs?.find(l => l.agent === "Testing Agent")?.output || {};
  const testCoverage = testLog.coverage || 0;
  const testFramework = testLog.test_framework || "pytest";

  return (
    <div className="flex h-screen w-screen bg-dark-900 text-slate-100 overflow-hidden font-sans">
      
      {/* 1. SIDEBAR */}
      <div className="w-80 border-r border-slate-800 bg-[#0b1329] flex flex-col justify-between shrink-0">
        <div>
          {/* Sidebar Header */}
          <div className="p-4 border-b border-slate-800 flex items-center justify-between">
            <div className="flex items-center space-x-2">
              <Cpu className="text-blue-500 w-6 h-6 animate-pulse" />
              <span className="font-semibold text-lg tracking-wide bg-gradient-to-r from-blue-400 to-indigo-400 bg-clip-text text-transparent">
                Antigravity AI Engineer
              </span>
            </div>
            <button 
              onClick={() => setShowSettings(true)}
              className="text-slate-400 hover:text-white transition-colors"
              title="Settings"
            >
              <Settings className="w-5 h-5" />
            </button>
          </div>

          {/* New Session Action */}
          <div className="p-3">
            <button 
              onClick={handleCreateConversation}
              className="w-full flex items-center justify-center space-x-2 py-2 px-4 bg-blue-600 hover:bg-blue-700 text-white rounded-lg font-medium transition-all shadow-md shadow-blue-900/30"
            >
              <Plus className="w-4 h-4" />
              <span>New Session</span>
            </button>
          </div>

          {/* Simulation Toggle Board */}
          <div className="mx-3 my-2 p-3 bg-dark-900/60 border border-slate-800 rounded-lg">
            <div className="flex items-center justify-between mb-2">
              <div className="flex items-center space-x-1.5">
                <Sparkles className="w-4 h-4 text-amber-500" />
                <span className="text-xs font-semibold text-slate-300">Simulation Engine</span>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input 
                  type="checkbox" 
                  checked={settings.simulation_mode} 
                  onChange={(e) => handleUpdateSettings({ simulation_mode: e.target.checked })}
                  className="sr-only peer"
                />
                <div className="w-9 h-5 bg-slate-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full rtl:peer-checked:after:-translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-slate-300 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-blue-600"></div>
              </label>
            </div>
            <p className="text-[11px] text-slate-400 leading-relaxed">
              {settings.simulation_mode 
                ? "Simulating full SDLC agent pipelines locally. No OpenAI/Tavily API key required."
                : "Active mode. Generates code, runs reviews, and crawls endpoints using external LLM APIs."}
            </p>
          </div>

          {/* Quickstart Templates */}
          <div className="px-3 py-2">
            <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-2">Templates</div>
            <div className="space-y-1.5">
              {[
                { title: "JWT Auth API", prompt: "Build a secure REST authentication system in FastAPI using JWT credentials and user DB models" },
                { title: "Todo Task Board", prompt: "Create a modular Todo task CRUD API utilizing Pydantic validations and SQLite storage" },
                { title: "WebSocket Chat Room", prompt: "Generate a real-time WebSocket connection manager chat server with client endpoints" }
              ].map((tpl, i) => (
                <button
                  key={i}
                  onClick={() => {
                    if (isRunning) return;
                    setCustomPrompt(tpl.prompt);
                    runAssistantPipeline(tpl.prompt);
                  }}
                  className="w-full text-left px-3 py-1.5 rounded bg-dark-900/30 hover:bg-dark-900 border border-slate-800/40 hover:border-slate-700 text-xs text-slate-300 flex items-center justify-between group transition-all"
                  disabled={isRunning}
                >
                  <span>{tpl.title}</span>
                  <ChevronRight className="w-3.5 h-3.5 opacity-0 group-hover:opacity-100 text-blue-500 transition-opacity" />
                </button>
              ))}
            </div>
          </div>

          {/* History List */}
          <div className="px-3 py-4 border-t border-slate-800/50 mt-4 overflow-y-auto max-h-[350px]">
            <div className="text-[11px] font-bold text-slate-400 uppercase tracking-wider mb-2">History Sessions</div>
            {conversations.length === 0 ? (
              <div className="text-xs text-slate-500 italic p-3 text-center">No active sessions.</div>
            ) : (
              <div className="space-y-1">
                {conversations.map((conv) => (
                  <div
                    key={conv.id}
                    onClick={() => selectConversation(conv.id)}
                    className={`flex items-center justify-between px-3 py-2.5 rounded-lg cursor-pointer transition-all border ${
                      activeConv === conv.id
                        ? "bg-blue-600/10 border-blue-500/30 text-white"
                        : "bg-transparent border-transparent hover:bg-slate-800/30 text-slate-400 hover:text-slate-200"
                    }`}
                  >
                    <div className="flex items-center space-x-2 overflow-hidden mr-2">
                      <MessageSquare className="w-4 h-4 text-slate-400 shrink-0" />
                      <span className="text-xs font-medium truncate">{conv.title}</span>
                    </div>
                    <button
                      onClick={(e) => handleDeleteConversation(conv.id, e)}
                      className="text-slate-500 hover:text-red-400 transition-colors p-1"
                      title="Delete Session"
                    >
                      <Trash2 className="w-3.5 h-3.5" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="p-3 border-t border-slate-800 bg-[#090f20] flex items-center justify-between text-xs text-slate-500">
          <span>Active Session ID: {activeConv || "None"}</span>
          <span className="flex items-center space-x-1">
            <span className={`w-2 h-2 rounded-full ${settings.simulation_mode ? "bg-amber-400 animate-pulse" : "bg-emerald-400 animate-pulse"}`}></span>
            <span className="capitalize">{settings.simulation_mode ? "Simulation" : "Live"}</span>
          </span>
        </div>
      </div>

      {/* 2. CHAT & DYNAMIC AGENT STEPS (Left Half) */}
      <div className="w-[500px] border-r border-slate-800 flex flex-col justify-between shrink-0 bg-dark-800/30">
        
        {/* Chat Header */}
        <div className="p-4 border-b border-slate-800 flex items-center justify-between bg-dark-900/40">
          <div>
            <h2 className="font-semibold text-sm">SDLC Orchestrator Logs</h2>
            <p className="text-[11px] text-slate-500">Real-time multi-agent cooperation steps</p>
          </div>
          {isRunning && (
            <div className="flex items-center space-x-1.5 text-xs text-blue-400">
              <RefreshCw className="w-3.5 h-3.5 animate-spin" />
              <span>Orchestrating...</span>
            </div>
          )}
        </div>

        {/* Live Stepper Board */}
        {(isRunning || displayLogs?.length > 0) && (
          <div className="p-4 bg-dark-900/50 border-b border-slate-800">
            <div className="flex items-center justify-between mb-3 text-[11px] font-semibold text-slate-400 uppercase tracking-wider">
              <span>Agent Sequence Map</span>
              {isRunning && <span className="text-blue-400 lowercase">Executing {currentStep}...</span>}
            </div>
            
            {/* Horizontal Stepper Layout */}
            <div className="flex items-center justify-between">
              {stepsList.map((st, index) => {
                const isCompleted = displayLogs?.some(l => l.agent.toLowerCase().includes(st.key)) && currentStep !== st.key;
                const isCurrent = currentStep === st.key;
                
                return (
                  <div key={st.key} className="flex items-center flex-1 last:flex-initial">
                    <div className="flex flex-col items-center relative">
                      <div className={`w-6 h-6 rounded-full flex items-center justify-center text-[10px] font-bold border transition-all ${
                        isCompleted 
                          ? "bg-blue-600 border-blue-500 text-white" 
                          : isCurrent 
                            ? "bg-slate-800 border-blue-400 text-blue-400 animate-pulse-ring" 
                            : "bg-dark-900 border-slate-700 text-slate-500"
                      }`}>
                        {isCompleted ? "✓" : index + 1}
                      </div>
                      <span className={`text-[10px] mt-1 font-medium transition-colors ${
                        isCurrent ? "text-blue-400" : isCompleted ? "text-slate-300" : "text-slate-500"
                      }`}>
                        {st.label}
                      </span>
                    </div>
                    {index < stepsList.length - 1 && (
                      <div className={`h-0.5 flex-1 mx-2 transition-colors ${
                        isCompleted ? "bg-blue-600" : "bg-slate-800"
                      }`}></div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Conversation Message Pane */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {messages.length === 0 ? (
            <div className="h-full flex flex-col items-center justify-center text-center p-6 text-slate-500">
              <Cpu className="w-12 h-12 text-slate-700 mb-3" />
              <h3 className="font-semibold text-sm text-slate-400 mb-1">Autonomous Agent Workspace</h3>
              <p className="text-xs max-w-xs leading-relaxed">
                Provide instructions to design, code, analyze, test, and document your app components automatically.
              </p>
            </div>
          ) : (
            <>
              {messages.map((msg) => (
                <div 
                  key={msg.id} 
                  className={`flex ${msg.role === "user" ? "justify-end" : "justify-start"}`}
                >
                  <div className={`max-w-[85%] rounded-lg p-3 text-xs leading-relaxed border ${
                    msg.role === "user"
                      ? "bg-blue-600/10 border-blue-500/20 text-slate-100"
                      : "bg-[#11192e] border-slate-800/80 text-slate-300"
                  }`}>
                    {/* Role header */}
                    <div className="flex items-center space-x-1.5 mb-1.5 font-bold text-[10px] tracking-wider uppercase">
                      <span>{msg.role === "user" ? "Developer" : "Antigravity Assistant"}</span>
                      {msg.role !== "user" && <span className="px-1 py-0.5 rounded bg-blue-900/60 text-blue-400 text-[9px]">orchestrator</span>}
                    </div>
                    
                    {/* Content text */}
                    <p className="whitespace-pre-line">{msg.content}</p>
                  </div>
                </div>
              ))}
              
              {/* Active logging block during runs */}
              {isRunning && currentStep && (
                <div className="flex justify-start">
                  <div className="max-w-[90%] w-full rounded-lg p-3 bg-slate-900/40 border border-dashed border-slate-800 text-xs space-y-2">
                    <div className="flex items-center space-x-2">
                      <RefreshCw className="w-3.5 h-3.5 text-blue-500 animate-spin" />
                      <span className="font-bold text-[10px] tracking-wider uppercase text-blue-500">
                        Agent Thinking: {currentStep.toUpperCase()}
                      </span>
                    </div>
                    <div className="text-[11px] text-slate-400 font-mono italic animate-pulse">
                      Generating files, resolving dependencies, preparing coverage report...
                    </div>
                  </div>
                </div>
              )}
            </>
          )}
          <div ref={messagesEndRef} />
        </div>

        {/* Detailed agent logs inspector */}
        {displayLogs?.length > 0 && (
          <div className="border-t border-slate-800 bg-[#090f20]/90 max-h-56 overflow-y-auto">
            <div className="p-2.5 bg-dark-900 border-b border-slate-800 flex items-center justify-between text-[11px] font-bold text-slate-400 tracking-wide uppercase">
              <span className="flex items-center space-x-1.5">
                <Terminal className="w-3.5 h-3.5 text-slate-400" />
                <span>Agent Execution Details</span>
              </span>
              <span className="text-[9px] text-slate-500 font-normal capitalize">Pipeline Steps: {displayLogs.length}</span>
            </div>
            <div className="p-3 space-y-2.5">
              {displayLogs.map((log, i) => (
                <div key={i} className="border-b border-slate-800/50 last:border-b-0 pb-2.5 last:pb-0">
                  <div className="flex items-center space-x-1.5 text-[11px] font-bold text-blue-400 mb-1">
                    <span className="w-1.5 h-1.5 rounded-full bg-blue-500"></span>
                    <span>{log.agent}</span>
                  </div>
                  <p className="text-[11px] text-slate-400 leading-normal pl-3 font-mono break-words">{log.logs}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Chat Input Field */}
        <div className="p-3 border-t border-slate-800 bg-dark-900/50">
          <form 
            onSubmit={(e) => {
              e.preventDefault();
              runAssistantPipeline(customPrompt);
            }}
            className="flex items-center space-x-2"
          >
            <input
              type="text"
              value={customPrompt}
              onChange={(e) => setCustomPrompt(e.target.value)}
              placeholder="e.g. Build an API with authentication using JWT..."
              className="flex-1 px-3 py-2 bg-dark-900 border border-slate-800 focus:border-blue-500 focus:outline-none rounded-lg text-xs transition-colors"
              disabled={isRunning || !activeConv}
            />
            <button
              type="submit"
              disabled={isRunning || !activeConv || !customPrompt.trim()}
              className="px-4 py-2 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-800 text-white disabled:text-slate-500 rounded-lg text-xs font-semibold flex items-center space-x-1.5 transition-colors cursor-pointer"
            >
              <span>Compile</span>
            </button>
          </form>
        </div>
      </div>

      {/* 3. WORKSPACE CONSOLE & EDITOR (Right Half) */}
      <div className="flex-1 flex flex-col bg-dark-900">
        
        {/* Workspace Tab Header */}
        <div className="flex items-center justify-between border-b border-slate-800 bg-dark-900/40 shrink-0 px-4">
          <div className="flex space-x-1 mt-1">
            {[
              { id: "editor", label: "Code Files", icon: FileCode },
              { id: "review", label: "Quality Audit", icon: ShieldAlert },
              { id: "tests", label: "Test Cases", icon: Play },
              { id: "docs", label: "Docs & Architecture", icon: FileText }
            ].map(tab => {
              const Icon = tab.icon;
              return (
                <button
                  key={tab.id}
                  onClick={() => setActiveTab(tab.id)}
                  className={`flex items-center space-x-1.5 px-4 py-2.5 text-xs font-medium border-b-2 transition-all ${
                    activeTab === tab.id
                      ? "border-blue-500 text-white bg-blue-500/5"
                      : "border-transparent text-slate-400 hover:text-slate-200 hover:bg-slate-800/10"
                  }`}
                >
                  <Icon className="w-4 h-4 shrink-0" />
                  <span>{tab.label}</span>
                </button>
              );
            })}
          </div>
          
          {activeTab === "editor" && selectedFile && (
            <button
              onClick={handleRunCode}
              disabled={terminalRunning}
              className="flex items-center space-x-1.5 px-3 py-1 bg-emerald-600/15 hover:bg-emerald-600 border border-emerald-500/20 text-emerald-400 hover:text-white rounded text-[11px] font-semibold transition-all disabled:opacity-50"
            >
              {terminalRunning ? (
                <>
                  <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                  <span>Running...</span>
                </>
              ) : (
                <>
                  <Play className="w-3.5 h-3.5" />
                  <span>Execute File</span>
                </>
              )}
            </button>
          )}
        </div>

        {/* Panel Content Router */}
        <div className="flex-1 overflow-hidden flex">
          
          {/* TAB 1: CODE FILES (With File Explorer inside) */}
          {activeTab === "editor" && (
            <div className="flex-1 flex overflow-hidden">
              
              {/* Micro File Explorer */}
              <div className="w-56 border-r border-slate-800/60 bg-[#090e1a] overflow-y-auto p-3 flex flex-col justify-between shrink-0">
                <div>
                  <div className="flex items-center space-x-1.5 text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-3">
                    <Folder className="w-3.5 h-3.5" />
                    <span>Workspace Files</span>
                  </div>
                  {files.length === 0 ? (
                    <div className="text-xs text-slate-500 italic p-2 text-center">No source files.</div>
                  ) : (
                    <div className="space-y-1">
                      {files
                        .filter(f => f.type === "source" || f.type === "test" || f.file_path === "README.md")
                        .map(file => (
                          <div
                            key={file.id}
                            onClick={() => setSelectedFile(file)}
                            className={`flex items-center space-x-2 px-2.5 py-2 rounded cursor-pointer transition-all text-xs border ${
                              selectedFile?.id === file.id
                                ? "bg-slate-800 text-white border-slate-700"
                                : "bg-transparent border-transparent hover:bg-slate-800/40 text-slate-400 hover:text-slate-200"
                            }`}
                          >
                            <FileCode className={`w-3.5 h-3.5 shrink-0 ${file.type === "test" ? "text-emerald-400" : "text-blue-400"}`} />
                            <span className="truncate font-mono">{file.file_path}</span>
                          </div>
                        ))}
                    </div>
                  )}
                </div>
              </div>

              {/* Code Viewer Panel */}
              <div className="flex-1 flex flex-col bg-[#0b0f19] overflow-hidden">
                <div className="px-4 py-2 bg-dark-900/80 border-b border-slate-800 flex items-center justify-between text-xs text-slate-400 font-mono">
                  <span>{selectedFile ? selectedFile.file_path : "No file selected"}</span>
                  {selectedFile && <span className="text-[10px] text-slate-600 capitalize">Type: {selectedFile.type}</span>}
                </div>
                
                {/* Code Container */}
                <div className="flex-1 overflow-auto p-4 font-mono text-xs leading-relaxed text-slate-200 bg-[#080c14]">
                  {selectedFile ? (
                    <pre className="whitespace-pre overflow-x-auto selection:bg-blue-600/30 selection:text-white">
                      <code>{selectedFile.content}</code>
                    </pre>
                  ) : (
                    <div className="h-full flex items-center justify-center text-slate-500 italic text-center p-6">
                      No code file available. Select a workspace file or compile a project request.
                    </div>
                  )}
                </div>

                {/* Simulated/Safe Sandbox Output Terminal */}
                <div className="h-44 border-t border-slate-800 bg-dark-900 flex flex-col shrink-0">
                  <div className="px-3 py-1.5 bg-[#0e172a] border-b border-slate-800 flex items-center justify-between text-[10px] font-bold text-slate-400 tracking-wide uppercase">
                    <span className="flex items-center space-x-1.5">
                      <Terminal className="w-3.5 h-3.5 text-slate-400" />
                      <span>Console Sandbox Terminal Output</span>
                    </span>
                    {terminalRunning && (
                      <span className="text-emerald-400 animate-pulse">Running process...</span>
                    )}
                  </div>
                  <div className="flex-1 p-3 overflow-y-auto font-mono text-[11px] bg-dark-900 text-slate-300 whitespace-pre">
                    {terminalOutput || (
                      <span className="text-slate-500 italic">Click "Execute File" above to execute current python file safely in sandbox.</span>
                    )}
                  </div>
                </div>
              </div>
            </div>
          )}

          {/* TAB 2: CODE REVIEW QUALITY AUDIT */}
          {activeTab === "review" && (
            <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-[#0b0f19]">
              {displayLogs?.length === 0 || !reviewLog.score ? (
                <div className="h-full flex flex-col items-center justify-center text-slate-500 italic p-6">
                  No review feedback generated yet. Compile a session request to run static audits.
                </div>
              ) : (
                <>
                  {/* Score & Verdict Card */}
                  <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                    <div className="p-4 bg-dark-900/60 border border-slate-800 rounded-lg flex flex-col items-center justify-center text-center">
                      <div className="text-3xl font-extrabold text-blue-400 mb-1">{reviewScore}/100</div>
                      <span className="text-[10px] font-bold uppercase tracking-wide text-slate-400">Quality Score</span>
                    </div>
                    <div className="p-4 bg-dark-900/60 border border-slate-800 rounded-lg flex flex-col items-center justify-center text-center">
                      <div className={`text-xl font-bold mb-1 ${reviewLog.can_be_approved ? "text-emerald-400" : "text-amber-500"}`}>
                        {reviewLog.can_be_approved ? "APPROVED" : "CHANGES REQ"}
                      </div>
                      <span className="text-[10px] font-bold uppercase tracking-wide text-slate-400">Security Verdict</span>
                    </div>
                    <div className="p-4 bg-dark-900/60 border border-slate-800 rounded-lg flex flex-col items-center justify-center text-center">
                      <div className="text-xl font-bold text-red-400 mb-1">{reviewIssues.length}</div>
                      <span className="text-[10px] font-bold uppercase tracking-wide text-slate-400">Defects Found</span>
                    </div>
                  </div>

                  {/* Issues Listing */}
                  <div className="bg-dark-900/40 border border-slate-800 rounded-lg overflow-hidden">
                    <div className="px-4 py-3 bg-[#0d1527] border-b border-slate-800 text-xs font-bold text-slate-300">
                      Detected Concerns & Vulnerabilities
                    </div>
                    {reviewIssues.length === 0 ? (
                      <div className="p-4 text-xs text-slate-500 italic text-center">No issues detected! Clean project score.</div>
                    ) : (
                      <div className="divide-y divide-slate-800">
                        {reviewIssues.map((issue, i) => (
                          <div key={i} className="p-4 flex items-start space-x-3 text-xs">
                            <ShieldAlert className={`w-5 h-5 shrink-0 ${
                              issue.severity === "High" ? "text-red-400" : issue.severity === "Medium" ? "text-amber-400" : "text-blue-400"
                            }`} />
                            <div className="space-y-1">
                              <div className="flex items-center space-x-2">
                                <span className="font-bold text-slate-200">{issue.file}</span>
                                <span className={`px-1.5 py-0.5 rounded text-[9px] font-semibold ${
                                  issue.severity === "High" ? "bg-red-950 text-red-400" : issue.severity === "Medium" ? "bg-amber-950 text-amber-400" : "bg-blue-950 text-blue-400"
                                }`}>
                                  {issue.severity} Severity
                                </span>
                              </div>
                              <p className="text-slate-300 text-[11px] leading-relaxed">{issue.description}</p>
                              <div className="text-[10px] font-mono text-slate-400 leading-normal pl-2 border-l border-slate-700 bg-slate-900/30 p-1.5 rounded">
                                <strong className="text-blue-400">Recommendation:</strong> {issue.suggestion}
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Strengths Card */}
                  <div className="bg-dark-900/40 border border-slate-800 rounded-lg overflow-hidden">
                    <div className="px-4 py-3 bg-[#0d1527] border-b border-slate-800 text-xs font-bold text-slate-300">
                      Code Strengths & Compliance
                    </div>
                    <div className="p-4 space-y-2">
                      {reviewStrengths.map((str, i) => (
                        <div key={i} className="flex items-center space-x-2 text-xs text-slate-300">
                          <CheckCircle className="w-4 h-4 text-emerald-400 shrink-0" />
                          <span>{str}</span>
                        </div>
                      ))}
                    </div>
                  </div>
                </>
              )}
            </div>
          )}

          {/* TAB 3: TEST CASES INTERFACE */}
          {activeTab === "tests" && (
            <div className="flex-1 overflow-y-auto p-6 space-y-6 bg-[#0b0f19]">
              {displayLogs?.length === 0 || !testLog.coverage ? (
                <div className="h-full flex flex-col items-center justify-center text-slate-500 italic p-6">
                  No unit tests generated. Compile a requirement request to view test suites.
                </div>
              ) : (
                <>
                  {/* Coverage Gauge */}
                  <div className="p-5 bg-dark-900/50 border border-slate-800 rounded-lg space-y-3">
                    <div className="flex items-center justify-between text-xs">
                      <span className="font-bold text-slate-300">Total Code Coverage (Mocked)</span>
                      <span className="font-mono font-bold text-emerald-400">{testCoverage}%</span>
                    </div>
                    <div className="w-full bg-slate-800 h-2 rounded-full overflow-hidden">
                      <div className="bg-emerald-500 h-full" style={{ width: `${testCoverage}%` }}></div>
                    </div>
                    <p className="text-[10px] text-slate-400 leading-normal">
                      Based on AST analysis of files matching route handlers, input validation checks, and database adapters. Framework: <strong className="font-mono text-blue-400">{testFramework}</strong>
                    </p>
                  </div>

                  {/* Generated Test Files List */}
                  <div className="space-y-4">
                    <div className="text-xs font-bold text-slate-400 uppercase tracking-wider">Test Suite Code</div>
                    {testLog.test_files && Object.entries(testLog.test_files).map(([fpath, code], i) => (
                      <div key={i} className="border border-slate-800 bg-[#080d19] rounded-lg overflow-hidden">
                        <div className="px-4 py-2.5 bg-[#0e172a] border-b border-slate-800 flex items-center justify-between text-xs text-slate-300 font-mono">
                          <span>{fpath}</span>
                          <span className="text-[10px] text-slate-500">Assertion Tests</span>
                        </div>
                        <div className="p-4 max-h-[300px] overflow-y-auto font-mono text-[11px] text-slate-300 bg-[#050912]">
                          <pre className="whitespace-pre overflow-x-auto"><code>{code}</code></pre>
                        </div>
                      </div>
                    ))}
                  </div>
                </>
              )}
            </div>
          )}

          {/* TAB 4: DOCS & ARCHITECTURE */}
          {activeTab === "docs" && (
            <div className="flex-1 overflow-y-auto p-6 bg-[#0b0f19]">
              {!readmeFile ? (
                <div className="h-full flex flex-col items-center justify-center text-slate-500 italic p-6">
                  No system documentation compiled yet. Generate a project using templates or prompts.
                </div>
              ) : (
                <div className="max-w-3xl mx-auto space-y-6">
                  
                  {/* Architecture Diagram Renderer (Standard flow drawing using elements) */}
                  <div className="p-4 bg-dark-900 border border-slate-800 rounded-lg">
                    <div className="flex items-center space-x-1.5 text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-4 border-b border-slate-800/80 pb-2">
                      <Layers className="w-4 h-4 text-blue-500" />
                      <span>Architecture Diagram: System Lifecycle map</span>
                    </div>
                    
                    {/* Visual Interactive Map of the Generated Server */}
                    <div className="flex flex-col items-center justify-center p-6 bg-[#090d16]/80 rounded border border-slate-800/60 text-xs text-slate-300 space-y-4">
                      <div className="flex items-center justify-center space-x-8">
                        <div className="px-4 py-2 border border-blue-500 bg-blue-500/10 rounded flex flex-col items-center">
                          <span className="font-bold text-[10px] text-blue-400">CLIENT</span>
                          <span>HTTP / Web UI</span>
                        </div>
                        <ChevronRight className="w-5 h-5 text-slate-600" />
                        <div className="px-4 py-2 border border-purple-500 bg-purple-500/10 rounded flex flex-col items-center">
                          <span className="font-bold text-[10px] text-purple-400">MIDDLEWARE</span>
                          <span>JWT / Auth Depends</span>
                        </div>
                        <ChevronRight className="w-5 h-5 text-slate-600" />
                        <div className="px-4 py-2 border border-emerald-500 bg-emerald-500/10 rounded flex flex-col items-center">
                          <span className="font-bold text-[10px] text-emerald-400">ROUTER</span>
                          <span>FastAPI App Core</span>
                        </div>
                      </div>
                      <div className="h-5 w-0.5 bg-slate-700"></div>
                      <div className="px-4 py-2 border border-cyan-500 bg-cyan-500/10 rounded flex flex-col items-center w-48">
                        <span className="font-bold text-[10px] text-cyan-400">DATABASE</span>
                        <span>SQLAlchemy engine (SQLite)</span>
                      </div>
                    </div>
                  </div>

                  {/* README Markdown rendering block */}
                  <div className="p-6 bg-[#090f1d] border border-slate-800 rounded-lg text-slate-300 text-xs leading-relaxed space-y-4">
                    <div className="flex items-center space-x-2 text-[10px] font-bold text-slate-400 uppercase tracking-wider mb-2 border-b border-slate-800 pb-2">
                      <FileBadge className="w-4 h-4 text-emerald-400" />
                      <span>Project README.md</span>
                    </div>
                    <pre className="font-sans whitespace-pre-wrap select-text selection:bg-blue-600/30">
                      {readmeFile.content}
                    </pre>
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </div>

      {/* 4. SETTINGS MODAL DIALOG */}
      {showSettings && (
        <div className="fixed inset-0 bg-black/60 backdrop-blur-sm flex items-center justify-center z-50 p-4">
          <div className="w-full max-w-md bg-[#0f182e] border border-slate-800 rounded-lg shadow-2xl overflow-hidden text-xs">
            <div className="px-4 py-3 bg-dark-900 border-b border-slate-800 flex items-center justify-between">
              <span className="font-bold text-sm text-slate-200">System Integration Parameters</span>
              <button 
                onClick={() => setShowSettings(false)}
                className="text-slate-400 hover:text-white text-lg font-semibold"
              >
                &times;
              </button>
            </div>
            <div className="p-4 space-y-4">
              
              {/* Simulation Mode Info */}
              <div className="p-3 bg-blue-600/10 border border-blue-500/20 rounded-lg space-y-1">
                <div className="flex items-center space-x-1.5 text-blue-400 font-bold">
                  <Info className="w-3.5 h-3.5" />
                  <span>Simulation Toggle Enabled</span>
                </div>
                <p className="text-[11px] text-slate-400 leading-normal">
                  In Simulation Mode, the agent workflow coordinates simulated nodes without calling external APIs. Set keys below and turn off simulation to query live endpoints.
                </p>
              </div>

              {/* OpenAI Key */}
              <div className="space-y-1.5">
                <label className="block text-slate-300 font-medium">OpenAI API Key (Live Agents)</label>
                <input
                  type="password"
                  value={settings.openai_key}
                  onChange={(e) => handleUpdateSettings({ openai_key: e.target.value })}
                  placeholder="sk-..."
                  className="w-full px-3 py-2 bg-dark-900 border border-slate-800 rounded focus:border-blue-500 focus:outline-none font-mono"
                />
              </div>

              {/* Tavily Key */}
              <div className="space-y-1.5">
                <label className="block text-slate-300 font-medium">Tavily Web Search Key (Researcher)</label>
                <input
                  type="password"
                  value={settings.tavily_key}
                  onChange={(e) => handleUpdateSettings({ tavily_key: e.target.value })}
                  placeholder="tvly-..."
                  className="w-full px-3 py-2 bg-dark-900 border border-slate-800 rounded focus:border-blue-500 focus:outline-none font-mono"
                />
              </div>

            </div>
            <div className="px-4 py-3 bg-dark-900 border-t border-slate-800 flex justify-end">
              <button
                onClick={() => setShowSettings(false)}
                className="px-4 py-1.5 bg-blue-600 hover:bg-blue-700 text-white rounded font-semibold transition-colors cursor-pointer"
              >
                Done
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
