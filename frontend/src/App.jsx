import { useState, useRef, useEffect } from "react";
import {
  Upload,
  FileText,
  MessageSquare,
  Send,
  Loader2,
  CheckCircle,
  Circle,
  Sparkles,
  Youtube,
  Link,
  Bot,
  User
} from "lucide-react";
import "./App.css";

const API_BASE = "http://127.0.0.1:8000";

function App() {
  const [activeTab, setActiveTab] = useState("upload"); // 'upload' or 'youtube'
  const [file, setFile] = useState(null);
  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [videoId, setVideoId] = useState("");
  const [uploadStatus, setUploadStatus] = useState("");
  const [summary, setSummary] = useState("");
  const [transcript, setTranscript] = useState("");
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [chatHistory, setChatHistory] = useState([
    { type: "ai", content: "Hello! Upload a video or paste a YouTube URL to get started." }
  ]);
  const [processingStep, setProcessingStep] = useState(0); // 0: Idle, 1: Uploading, 2: Transcribing, 3: Summarizing, 4: Done

  const chatEndRef = useRef(null);

  const scrollToBottom = () => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [chatHistory]);

  const handleFileChange = (e) => {
    setFile(e.target.files[0] || null);
  };

  const processVideo = async (endpoint, body, isJson = false) => {
    setLoading(true);
    setUploadStatus("Processing...");
    setSummary("");
    setTranscript("");
    setVideoId("");
    setProcessingStep(1);

    const sourceName = activeTab === 'upload' ? file.name : "YouTube Video";
    setChatHistory(prev => [...prev, { type: "ai", content: `Processing ${sourceName}... This might take a moment.` }]);

    try {
      const options = {
        method: "POST",
        body: body,
      };

      if (isJson) {
        options.headers = { "Content-Type": "application/json" };
      }

      const res = await fetch(`${API_BASE}${endpoint}`, options);

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "Processing failed");
      }

      const data = await res.json();

      if (data.status === 'processed') {
        setVideoId(data.video_id);
        setProcessingStep(3);

        // Fetch summary
        const summaryRes = await fetch(`${API_BASE}/api/videos/${data.video_id}/summary`);
        const summaryData = await summaryRes.json();

        // summaryData is now { summary: "...", questions: [...] }
        setSummary(summaryData.summary);

        setProcessingStep(4); // Done

        setChatHistory(prev => [
          ...prev,
          { type: 'ai', content: "Video processed successfully! Here is a summary:" },
          { type: 'ai', content: summaryData.summary }
        ]);

        // Add suggested questions to chat history if available
        if (summaryData.questions && summaryData.questions.length > 0) {
          setChatHistory(prev => [
            ...prev,
            { type: 'ai', content: "Here are some questions you might want to ask:", isQuestionList: true, questions: summaryData.questions }
          ]);
        } else {
          setChatHistory(prev => [...prev, { type: 'ai', content: "I'm ready to answer your questions!" }]);
        }
      }

    } catch (err) {
      console.error(err);
      setUploadStatus("Error");
      setChatHistory(prev => [...prev, { type: "ai", content: `Error: ${err.message}` }]);
      setProcessingStep(0);
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = () => {
    if (!file) {
      alert("Please choose a file first.");
      return;
    }
    const formData = new FormData();
    formData.append("file", file);
    processVideo("/api/videos/upload", formData);
  };

  const handleYoutubeSubmit = () => {
    if (!youtubeUrl) {
      alert("Please enter a YouTube URL.");
      return;
    }
    processVideo("/api/videos/youtube", JSON.stringify({ url: youtubeUrl }), true);
  };

  const handleAskQuestion = async (questionText = null) => {
    const q = questionText || question;
    if (!q) return;

    // Add user message
    setChatHistory(prev => [...prev, { type: 'user', content: q }]);
    if (!questionText) setQuestion(''); // Clear input if it was typed

    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/videos/${videoId}/qa`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question: q }),
      });

      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || "QA failed");
      }

      const data = await res.json();
      setChatHistory(prev => [...prev, { type: 'ai', content: data.answer }]);

    } catch (err) {
      console.error(err);
      setChatHistory(prev => [...prev, { type: 'ai', content: `Error: ${err.message}` }]);
    } finally {
      setLoading(false);
    }
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleAskQuestion();
    }
  };

  return (
    <div className="app">
      <header className="header">
        <h1>QueryLens <Sparkles style={{ display: 'inline', marginLeft: '10px' }} size={32} color="#a855f7" /></h1>
        <p>Unlock insights from your videos with Gemini AI</p>
      </header>

      <div className="main-grid">
        {/* Left Column: Upload & Status */}
        <div className="left-col">
          <div className="glass-card">
            <h2 className="card-title">
              {activeTab === 'upload' ? <Upload size={20} /> : <Youtube size={20} />}
              Add Content
            </h2>

            <div className="tabs">
              <button
                className={`tab-btn ${activeTab === 'upload' ? 'active' : ''}`}
                onClick={() => setActiveTab('upload')}
              >
                <Upload size={16} /> File Upload
              </button>
              <button
                className={`tab-btn ${activeTab === 'youtube' ? 'active' : ''}`}
                onClick={() => setActiveTab('youtube')}
              >
                <Youtube size={16} /> YouTube URL
              </button>
            </div>

            {activeTab === 'upload' ? (
              <>
                <div className={`upload-zone ${file ? 'active' : ''}`} onClick={() => document.getElementById('fileInput').click()}>
                  <Upload className="upload-icon" size={48} />
                  <p>Click to browse or drag file here</p>
                  <input
                    id="fileInput"
                    type="file"
                    onChange={handleFileChange}
                    style={{ display: 'none' }}
                  />
                  {file && <p className="file-name">{file.name}</p>}
                </div>
                <button
                  className="btn-primary"
                  onClick={handleUpload}
                  disabled={loading || !file}
                >
                  {loading ? <><Loader2 className="spin" size={18} /> Processing...</> : "Start Analysis"}
                </button>
              </>
            ) : (
              <>
                <div className="url-input-container">
                  <Link className="url-icon" size={20} />
                  <input
                    type="text"
                    className="url-input"
                    placeholder="Paste YouTube URL here..."
                    value={youtubeUrl}
                    onChange={(e) => setYoutubeUrl(e.target.value)}
                  />
                </div>
                <button
                  className="btn-primary"
                  onClick={handleYoutubeSubmit}
                  disabled={loading || !youtubeUrl}
                >
                  {loading ? <><Loader2 className="spin" size={18} /> Processing...</> : "Process YouTube Video"}
                </button>
              </>
            )}

            <div className="status-steps">
              <div className={`step ${processingStep >= 1 ? 'active' : ''}`}>
                <div className="step-icon">
                  {processingStep >= 1 ? <CheckCircle size={14} /> : <Circle size={14} />}
                </div>
                <span>Uploading</span>
              </div>
              <div className={`step ${processingStep >= 2 ? 'active' : ''}`}>
                <div className="step-icon">
                  {processingStep >= 2 ? <CheckCircle size={14} /> : <Circle size={14} />}
                </div>
                <span>Transcribing</span>
              </div>
              <div className={`step ${processingStep >= 3 ? 'active' : ''}`}>
                <div className="step-icon">
                  {processingStep >= 3 ? <CheckCircle size={14} /> : <Circle size={14} />}
                </div>
                <span>Summarizing</span>
              </div>
              <div className={`step ${processingStep >= 4 ? 'active' : ''}`}>
                <div className="step-icon">
                  {processingStep >= 4 ? <CheckCircle size={14} /> : <Circle size={14} />}
                </div>
                <span>Done</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right Column: Chat Interface */}
        <div className="right-col">
          <div className="glass-card chat-container">
            <h2 className="card-title"><MessageSquare size={20} /> AI Assistant</h2>

            <div className="chat-messages">
              {chatHistory.map((msg, idx) => (
                <div key={idx} className={`message-bubble ${msg.type}`}>
                  {msg.type === 'ai' && <Bot className="message-icon" size={18} />}
                  {msg.type === 'user' && <User className="message-icon" size={18} />}

                  <div className="message-content">
                    {msg.content}
                    {msg.isQuestionList && (
                      <div className="suggested-questions">
                        {msg.questions.map((q, idx) => (
                          <button
                            key={idx}
                            className="question-chip"
                            onClick={() => handleAskQuestion(q)}
                          >
                            {q}
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}
              {loading && (
                <div className="message-bubble ai">
                  <Bot className="message-icon" size={18} />
                  <div className="message-content">
                    <Loader2 className="spin" size={18} />
                  </div>
                </div>
              )}
              <div ref={chatEndRef} />
            </div>

            <div className="chat-input-area">
              <input
                type="text"
                className="chat-input"
                placeholder="Ask a question about the video..."
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                onKeyDown={handleKeyDown}
                disabled={!videoId || loading}
              />
              <button
                className="send-btn"
                onClick={() => handleAskQuestion()}
                disabled={!videoId || loading || !question.trim()}
              >
                <Send size={20} />
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
