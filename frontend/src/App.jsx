import React, { useState, useEffect, useRef } from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';

const API_BASE = 'http://localhost:8000';

const STEPS = {
  SETUP: 'SETUP',
  INTERVIEW: 'INTERVIEW',
  EVALUATION: 'EVALUATION'
};

function App() {
  const [step, setStep] = useState(STEPS.SETUP);
  const [loading, setLoading] = useState(false);
  
  // Setup State
  const [jobDescription, setJobDescription] = useState('');
  const [candidateResume, setCandidateResume] = useState('');
  
  // Interview State
  const [questions, setQuestions] = useState([]);
  const [transcript, setTranscript] = useState([]);
  const [currentQuestionId, setCurrentQuestionId] = useState(null);
  const [userInput, setUserInput] = useState('');
  
  // Evaluation State
  const [report, setReport] = useState(null);

  const chatEndRef = useRef(null);

  useEffect(() => {
    if (chatEndRef.current) {
      chatEndRef.current.scrollIntoView({ behavior: 'smooth' });
    }
  }, [transcript]);

  const handleStartInterview = async () => {
    if (!jobDescription || !candidateResume) return;
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/generate-questions`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ job_description: jobDescription, candidate_resume: candidateResume })
      });
      const data = await res.json();
      setQuestions(data.questions);
      
      // Start the conversation with the first question
      const firstChatRes = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question_set: data.questions,
          transcript: [],
          latest_candidate_response: "Hello, I am ready to start the interview.",
          current_question_id: null
        })
      });
      const chatData = await firstChatRes.json();
      
      setTranscript([
        { role: 'interviewer', content: chatData.next_message }
      ]);
      setCurrentQuestionId(chatData.new_question_id);
      setStep(STEPS.INTERVIEW);
    } catch (err) {
      console.error(err);
      alert('Failed to initialize interview.');
    } finally {
      setLoading(false);
    }
  };

  const handleSendMessage = async () => {
    if (!userInput.trim() || loading) return;
    
    const newTranscript = [...transcript, { role: 'candidate', content: userInput }];
    setTranscript(newTranscript);
    const candidateMsg = userInput;
    setUserInput('');
    setLoading(true);

    try {
      const res = await fetch(`${API_BASE}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question_set: questions,
          transcript: newTranscript,
          latest_candidate_response: candidateMsg,
          current_question_id: currentQuestionId
        })
      });
      const data = await res.json();
      
      setTranscript([...newTranscript, { role: 'interviewer', content: data.next_message }]);
      setCurrentQuestionId(data.new_question_id);
      
      if (data.action === 'conclude') {
        setTimeout(() => handleFinishInterview(newTranscript), 2000);
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };

  const handleFinishInterview = async (finalTranscript) => {
    setLoading(true);
    try {
      const res = await fetch(`${API_BASE}/api/evaluate`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          job_description: jobDescription,
          question_set: questions,
          transcript: finalTranscript
        })
      });
      const data = await res.json();
      setReport(data);
      setStep(STEPS.EVALUATION);
    } catch (err) {
      console.error(err);
      alert('Failed to generate evaluation report.');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="container">
      <header style={{ textAlign: 'center', marginBottom: '3rem' }}>
        <h1>Technical Interview Agent</h1>
        <p style={{ color: 'var(--text-secondary)' }}>Autonomous, structured technical evaluation powered by AI.</p>
      </header>

      {step === STEPS.SETUP && (
        <div className="glass-card">
          <h2>Interview Setup</h2>
          <div className="form-group">
            <label>Job Description</label>
            <textarea 
              rows="6" 
              placeholder="Paste the job requirements here..."
              value={jobDescription}
              onChange={(e) => setJobDescription(e.target.value)}
            />
          </div>
          <div className="form-group">
            <label>Candidate Profile / Resume</label>
            <textarea 
              rows="8" 
              placeholder="Paste candidate resume or LinkedIn summary here..."
              value={candidateResume}
              onChange={(e) => setCandidateResume(e.target.value)}
            />
          </div>
          <button 
            className="btn btn-primary" 
            onClick={handleStartInterview}
            disabled={loading || !jobDescription || !candidateResume}
          >
            {loading ? 'Analyzing...' : 'Generate Questions & Start Interview'}
          </button>
        </div>
      )}

      {step === STEPS.INTERVIEW && (
        <div className="glass-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1rem' }}>
            <h2>Live Interview</h2>
            <div className="score-badge">Session Active</div>
          </div>
          <div className="chat-container">
            {transcript.map((msg, idx) => (
              <div key={idx} className={`message ${msg.role}`}>
                {msg.content}
              </div>
            ))}
            {loading && (
              <div className="message interviewer" style={{ opacity: 0.7 }}>
                Interviewer is thinking...
              </div>
            )}
            <div ref={chatEndRef} />
          </div>
          <div className="chat-input-area">
            <input 
              type="text" 
              placeholder="Type your response..."
              value={userInput}
              onChange={(e) => setUserInput(e.target.value)}
              onKeyPress={(e) => e.key === 'Enter' && handleSendMessage()}
            />
            <button className="btn btn-primary" onClick={handleSendMessage} disabled={loading}>
              Send
            </button>
          </div>
        </div>
      )}

      {step === STEPS.EVALUATION && report && (
        <div className="glass-card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '2rem' }}>
            <h2>Evaluation Report</h2>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <div className="score-badge">Technical: {report.scores.technical_depth}/5</div>
              <div className="score-badge">Communication: {report.scores.communication}/5</div>
            </div>
          </div>
          <div className="report-content">
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {report.markdown_report}
            </ReactMarkdown>
          </div>
          <div style={{ marginTop: '2rem', textAlign: 'center' }}>
            <button className="btn btn-primary" onClick={() => window.location.reload()}>
              Start New Interview
            </button>
          </div>
        </div>
      )}
    </div>
  );
}

export default App;
