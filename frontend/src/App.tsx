import { useEffect, useRef, useState } from 'react';
import {
  AlertCircle,
  ClipboardList,
  FileCheck2,
  FlaskConical,
  GitCompare,
  Layers,
  Loader2,
  MessageSquareText,
  PanelRightClose,
  PanelRightOpen,
  RotateCcw,
  ShieldCheck,
  Sparkles,
} from 'lucide-react';
import {
  analyzeRequest,
  compareScope,
  fetchHealth,
  fetchSamples,
  generateBrief,
} from './api';
import { AnalysisView } from './components/AnalysisView';
import { BriefView } from './components/BriefView';
import { InterpretationLabView } from './components/InterpretationLabView';
import { QuestionsView } from './components/QuestionsView';
import { ScopeGuardView } from './components/ScopeGuardView';
import { SourcePanel } from './components/SourcePanel';
import type {
  AnalyzeResponse,
  BriefResponse,
  ClarificationQuestion,
  HealthResponse,
  InterpretationLabItem,
  RequirementItem,
  SampleRequestItem,
  ScopeCompareResponse,
} from './types';

type WorkflowTab =
  | 'input'
  | 'analysis'
  | 'lab'
  | 'questions'
  | 'brief'
  | 'scope-guard';

const VALID_TABS: WorkflowTab[] = [
  'input',
  'analysis',
  'lab',
  'questions',
  'brief',
  'scope-guard',
];

const STORAGE_KEY = 'briefready_workspace_v1';

function readTabFromHash(): WorkflowTab | null {
  const raw = window.location.hash.replace(/^#\/?/, '').trim() as WorkflowTab;
  return VALID_TABS.includes(raw) ? raw : null;
}

export default function App() {
  const [health, setHealth] = useState<HealthResponse | null>(null);
  const [apiBootstrapping, setApiBootstrapping] = useState(true);
  const [apiWakingSlowly, setApiWakingSlowly] = useState(false);
  const [apiOffline, setApiOffline] = useState(false);
  const [samples, setSamples] = useState<SampleRequestItem[]>([]);
  const [activeTab, setActiveTab] = useState<WorkflowTab>('input');

  const [requestText, setRequestText] = useState('');
  const [selectedSampleId, setSelectedSampleId] = useState<string | null>(null);
  const [useDemo, setUseDemo] = useState(true);

  const [analyzing, setAnalyzing] = useState(false);
  const [slowAnalyzeNotice, setSlowAnalyzeNotice] = useState(false);
  const [analyzeError, setAnalyzeError] = useState<string | null>(null);
  const [analysis, setAnalysis] = useState<AnalyzeResponse | null>(null);

  const analyzeInFlightRef = useRef(false);
  const scopeInFlightRef = useRef(false);
  const bootstrapInFlightRef = useRef(false);

  const [requirements, setRequirements] = useState<RequirementItem[]>([]);
  const [labItems, setLabItems] = useState<InterpretationLabItem[]>([]);
  const [questions, setQuestions] = useState<ClarificationQuestion[]>([]);
  const [focusedReqId, setFocusedReqId] = useState<string | null>(null);
  const [highlightedQuote, setHighlightedQuote] = useState<string | null>(null);
  const [showSourceSidebar, setShowSourceSidebar] = useState(true);

  // Brief state
  const [projectTitle, setProjectTitle] = useState('Client Project Brief');
  const [clientName, setClientName] = useState('Client');
  const [preparedBy, setPreparedBy] = useState('Team Cipher');
  const [customNotes, setCustomNotes] = useState('');
  const [brief, setBrief] = useState<BriefResponse | null>(null);
  const [briefLoading, setBriefLoading] = useState(false);

  // Scope Guard state
  const [followUpText, setFollowUpText] = useState('');
  const [scopeResult, setScopeResult] = useState<ScopeCompareResponse | null>(null);
  const [scopeLoading, setScopeLoading] = useState(false);
  const [scopeError, setScopeError] = useState<string | null>(null);

  const navigateToTab = (tab: WorkflowTab, hasAnalysis = Boolean(analysis)) => {
    const target = tab !== 'input' && !hasAnalysis ? 'input' : tab;
    setActiveTab(target);
    if (window.location.hash !== `#${target}`) {
      window.history.pushState(null, '', `#${target}`);
    }
  };

  const loadBackendBootstrap = () => {
    if (bootstrapInFlightRef.current) return;
    bootstrapInFlightRef.current = true;
    setApiOffline(false);
    setApiBootstrapping(true);
    setApiWakingSlowly(false);

    const slowTimer = window.setTimeout(() => {
      setApiWakingSlowly(true);
    }, 4000);

    Promise.allSettled([fetchHealth(), fetchSamples()])
      .then(([healthRes, samplesRes]) => {
        if (healthRes.status === 'fulfilled') {
          setHealth(healthRes.value);
          setApiOffline(false);
          if (healthRes.value.live_ai_configured) {
            setUseDemo(false);
          }
        } else {
          setHealth(null);
          setApiOffline(true);
        }

        if (samplesRes.status === 'fulfilled') {
          setSamples(samplesRes.value);
        }
      })
      .finally(() => {
        window.clearTimeout(slowTimer);
        bootstrapInFlightRef.current = false;
        setApiBootstrapping(false);
        setApiWakingSlowly(false);
      });
  };

  // Load health, samples, saved workspace, and sync browser hash navigation
  useEffect(() => {
    loadBackendBootstrap();

    let restoredAnalysis = false;
    try {
      const saved = localStorage.getItem(STORAGE_KEY);
      if (saved) {
        const parsed = JSON.parse(saved);
        if (parsed.analysis) {
          restoredAnalysis = true;
          setAnalysis(parsed.analysis);
          setRequestText(parsed.requestText || parsed.analysis.original_text);
          setRequirements(parsed.requirements || parsed.analysis.requirements);
          setLabItems(parsed.labItems || parsed.analysis.interpretation_lab);
          setQuestions(parsed.questions || parsed.analysis.clarification_questions);
          setProjectTitle(parsed.projectTitle || parsed.analysis.project_title_suggestion);
          setClientName(parsed.clientName || 'Client');
          setPreparedBy(parsed.preparedBy || 'Team Cipher');
          setCustomNotes(parsed.customNotes || '');
          setBrief(parsed.brief || null);
          setFollowUpText(parsed.followUpText || '');
          setScopeResult(parsed.scopeResult || null);
        }
      }
    } catch {
      // ignore corrupted local storage
    }

    const hashTab = readTabFromHash();
    if (hashTab && (hashTab === 'input' || restoredAnalysis)) {
      setActiveTab(hashTab);
    } else if (restoredAnalysis) {
      setActiveTab('analysis');
    } else {
      window.history.replaceState(null, '', '#input');
    }
  }, []);

  // Support browser back/forward buttons via hashchange/popstate
  useEffect(() => {
    const onHashChange = () => {
      const hashTab = readTabFromHash();
      if (!hashTab) return;
      if (hashTab !== 'input' && !analysis) {
        setActiveTab('input');
        window.history.replaceState(null, '', '#input');
        return;
      }
      setActiveTab(hashTab);
    };
    window.addEventListener('hashchange', onHashChange);
    return () => window.removeEventListener('hashchange', onHashChange);
  }, [analysis]);

  // Persist workspace state to localStorage
  useEffect(() => {
    if (!analysis) return;
    try {
      localStorage.setItem(
        STORAGE_KEY,
        JSON.stringify({
          analysis,
          requestText,
          requirements,
          labItems,
          questions,
          projectTitle,
          clientName,
          preparedBy,
          customNotes,
          brief,
          followUpText,
          scopeResult,
        })
      );
    } catch {
      // ignore storage quota errors
    }
  }, [
    analysis,
    requestText,
    requirements,
    labItems,
    questions,
    projectTitle,
    clientName,
    preparedBy,
    customNotes,
    brief,
    followUpText,
    scopeResult,
  ]);

  const handleLoadSample = (sample: SampleRequestItem) => {
    setSelectedSampleId(sample.id);
    setRequestText(sample.request_text);
    setFollowUpText(sample.follow_up_example);
    setAnalyzeError(null);
  };

  const syncBriefFromState = async (
    reqs: RequirementItem[],
    labs: InterpretationLabItem[],
    title: string,
    client: string,
    author: string,
    notes: string,
    origText: string
  ) => {
    setBriefLoading(true);
    try {
      const res = await generateBrief({
        project_title: title.trim() || 'Client Project Brief',
        client_name: client.trim() || 'Client',
        prepared_by: author.trim() || 'Team Cipher',
        original_text: origText,
        requirements: reqs,
        interpretation_lab: labs,
        custom_notes: notes,
      });
      setBrief(res);
    } catch {
      // Keep UI responsive if brief sync fails
    } finally {
      setBriefLoading(false);
    }
  };

  const handleAnalyze = async () => {
    if (analyzeInFlightRef.current) return;

    const trimmed = requestText.trim();
    if (trimmed.length === 0) {
      setAnalyzeError('Please paste a client project request or pick a sample scenario first.');
      return;
    }
    if (trimmed.length < 15) {
      setAnalyzeError(
        `Please enter at least 15 non-whitespace characters (${trimmed.length}/15 entered).`
      );
      return;
    }
    if (trimmed.length > 15000) {
      setAnalyzeError('Client request exceeds the 15,000 character limit. Please shorten it.');
      return;
    }

    analyzeInFlightRef.current = true;
    setAnalyzing(true);
    setSlowAnalyzeNotice(false);
    setAnalyzeError(null);

    const slowTimer = window.setTimeout(() => {
      setSlowAnalyzeNotice(true);
    }, 4500);

    try {
      const res = await analyzeRequest({
        request_text: trimmed,
        use_demo: useDemo,
        sample_id: selectedSampleId,
      });
      setAnalysis(res);
      setApiOffline(false);
      setRequirements(res.requirements);
      setLabItems(res.interpretation_lab);
      setQuestions(res.clarification_questions);
      setProjectTitle(res.project_title_suggestion);
      setScopeResult(null);
      setHighlightedQuote(null);
      setFocusedReqId(null);
      navigateToTab('analysis', true);

      await syncBriefFromState(
        res.requirements,
        res.interpretation_lab,
        res.project_title_suggestion,
        clientName,
        preparedBy,
        customNotes,
        res.original_text
      );
    } catch (err) {
      setAnalyzeError(
        err instanceof Error ? err.message : 'Unable to analyze request. Try Demo Mode or retry.'
      );
    } finally {
      window.clearTimeout(slowTimer);
      analyzeInFlightRef.current = false;
      setAnalyzing(false);
      setSlowAnalyzeNotice(false);
    }
  };

  const handleUpdateRequirement = (id: string, patch: Partial<RequirementItem>) => {
    const updated = requirements.map((r) => (r.id === id ? { ...r, ...patch } : r));
    setRequirements(updated);
    if (analysis) {
      syncBriefFromState(
        updated,
        labItems,
        projectTitle,
        clientName,
        preparedBy,
        customNotes,
        analysis.original_text
      );
    }
  };

  const handleSelectInterpretation = (
    reqId: string,
    optionId: string,
    confirmedLabel: string
  ) => {
    const updatedLabs = labItems.map((l) =>
      l.requirement_id === reqId ? { ...l, selected_option_id: optionId } : l
    );
    const updatedReqs = requirements.map((r) =>
      r.id === reqId
        ? {
            ...r,
            resolution_status: 'confirmed_by_client' as const,
            confirmed_meaning: confirmedLabel,
          }
        : r
    );
    setLabItems(updatedLabs);
    setRequirements(updatedReqs);

    if (analysis) {
      syncBriefFromState(
        updatedReqs,
        updatedLabs,
        projectTitle,
        clientName,
        preparedBy,
        customNotes,
        analysis.original_text
      );
    }
  };

  const handleMarkAwaitingConfirmation = (reqId: string) => {
    const updatedLabs = labItems.map((l) =>
      l.requirement_id === reqId ? { ...l, selected_option_id: null } : l
    );
    const updatedReqs = requirements.map((r) =>
      r.id === reqId
        ? {
            ...r,
            resolution_status: 'awaiting_confirmation' as const,
            confirmed_meaning: null,
          }
        : r
    );
    setLabItems(updatedLabs);
    setRequirements(updatedReqs);

    if (analysis) {
      syncBriefFromState(
        updatedReqs,
        updatedLabs,
        projectTitle,
        clientName,
        preparedBy,
        customNotes,
        analysis.original_text
      );
    }
  };

  const handleResetInterpretation = (reqId: string) => {
    const updatedLabs = labItems.map((l) =>
      l.requirement_id === reqId ? { ...l, selected_option_id: null } : l
    );
    const updatedReqs = requirements.map((r) =>
      r.id === reqId
        ? {
            ...r,
            resolution_status: 'unconfirmed' as const,
            confirmed_meaning: null,
          }
        : r
    );
    setLabItems(updatedLabs);
    setRequirements(updatedReqs);

    if (analysis) {
      syncBriefFromState(
        updatedReqs,
        updatedLabs,
        projectTitle,
        clientName,
        preparedBy,
        customNotes,
        analysis.original_text
      );
    }
  };

  const handleUpdateQuestion = (id: string, patch: Partial<ClarificationQuestion>) => {
    setQuestions((prev) => prev.map((q) => (q.id === id ? { ...q, ...patch } : q)));
  };

  const handleScopeCompare = async () => {
    if (!analysis || scopeInFlightRef.current) return;
    const trimmed = followUpText.trim();
    if (trimmed.length < 10) {
      setScopeError('Please enter at least 10 non-whitespace characters for the follow-up message.');
      return;
    }
    scopeInFlightRef.current = true;
    setScopeLoading(true);
    setScopeError(null);
    try {
      const res = await compareScope({
        baseline_requirements: requirements,
        follow_up_message: trimmed,
        agreed_brief_summary: brief?.confirmed_summary || [],
        use_demo: useDemo,
      });
      setScopeResult(res);
    } catch (err) {
      setScopeError(
        err instanceof Error ? err.message : 'Unable to compare follow-up message.'
      );
    } finally {
      scopeInFlightRef.current = false;
      setScopeLoading(false);
    }
  };

  const handleReset = () => {
    localStorage.removeItem(STORAGE_KEY);
    setAnalysis(null);
    setRequirements([]);
    setLabItems([]);
    setQuestions([]);
    setBrief(null);
    setScopeResult(null);
    setRequestText('');
    setFollowUpText('');
    setSelectedSampleId(null);
    setAnalyzeError(null);
    setScopeError(null);
    navigateToTab('input', false);
  };

  const activeSample = samples.find((s) => s.id === selectedSampleId);

  const navTabs: {
    id: WorkflowTab;
    label: string;
    icon: typeof ClipboardList;
    requiresAnalysis?: boolean;
    badge?: number;
  }[] = [
    { id: 'input', label: '1. Paste Request', icon: ClipboardList },
    {
      id: 'analysis',
      label: '2. Analysis & Risk Radar',
      icon: Layers,
      requiresAnalysis: true,
      badge: requirements.length || undefined,
    },
    {
      id: 'lab',
      label: '3. Interpretation Lab',
      icon: FlaskConical,
      requiresAnalysis: true,
      badge: labItems.length || undefined,
    },
    {
      id: 'questions',
      label: '4. Client Questions',
      icon: MessageSquareText,
      requiresAnalysis: true,
      badge: questions.length || undefined,
    },
    { id: 'brief', label: '5. Editable Brief', icon: FileCheck2, requiresAnalysis: true },
    { id: 'scope-guard', label: '6. Scope Guard', icon: GitCompare, requiresAnalysis: true },
  ];

  const showSplitSource = analysis !== null && activeTab !== 'input' && showSourceSidebar;
  const trimmedReqLength = requestText.trim().length;

  return (
    <div className="min-h-screen bg-canvas text-ink">
      {/* Top Header */}
      <header className="no-print border-b border-stoneBorder bg-surface">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center justify-between gap-4 px-4 py-4 sm:px-6">
          <div>
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-ink text-white">
                <ShieldCheck className="h-5 w-5" />
              </div>
              <div>
                <div className="flex items-center gap-2">
                  <span className="font-serif text-2xl tracking-tight text-ink">BriefReady</span>
                  <span className="rounded-full border border-stoneBorder bg-olive-light px-2.5 py-0.5 text-[11px] font-semibold text-olive-dark">
                    Team Cipher
                  </span>
                </div>
                <p className="text-xs text-mutedInk">
                  From vague requests to shared understanding.
                </p>
              </div>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5">
            {/* Mode Switcher */}
            <div className="flex items-center gap-2 rounded-xl border border-stoneBorder bg-canvas px-3 py-1.5 text-xs">
              <span
                className={`h-2 w-2 rounded-full ${
                  apiOffline
                    ? 'bg-rose-500'
                    : apiBootstrapping
                      ? 'animate-pulse bg-amber-400'
                      : useDemo || !health?.live_ai_configured
                        ? 'bg-amber-500'
                        : 'bg-emerald-500'
                }`}
              />
              <span className="font-medium text-ink">
                {apiOffline
                  ? 'API Offline (Check Connection)'
                  : apiBootstrapping && !health
                    ? 'Connecting to API...'
                    : useDemo
                      ? 'Demo Mode (No API Key Needed)'
                      : health?.live_ai_configured
                        ? `Live AI (${health.active_provider.toUpperCase()})`
                        : 'Demo Mode (Fallback)'}
              </span>
              {health?.live_ai_configured && !apiOffline && (
                <button
                  type="button"
                  onClick={() => setUseDemo((v) => !v)}
                  className="ml-1 rounded-lg border border-stoneBorder bg-surface px-2 py-0.5 text-[11px] font-semibold text-olive-dark hover:bg-olive-light"
                >
                  Switch to {useDemo ? 'Live AI' : 'Demo'}
                </button>
              )}
            </div>

            {analysis && activeTab !== 'input' && (
              <button
                type="button"
                onClick={() => setShowSourceSidebar((v) => !v)}
                className="inline-flex items-center gap-1.5 rounded-xl border border-stoneBorder bg-surface px-3 py-1.5 text-xs font-medium text-ink hover:bg-canvas"
              >
                {showSourceSidebar ? (
                  <>
                    <PanelRightClose className="h-3.5 w-3.5" /> Hide Source
                  </>
                ) : (
                  <>
                    <PanelRightOpen className="h-3.5 w-3.5" /> Show Source
                  </>
                )}
              </button>
            )}

            {analysis && (
              <button
                type="button"
                onClick={handleReset}
                className="inline-flex items-center gap-1.5 rounded-xl border border-stoneBorder bg-surface px-3 py-1.5 text-xs font-medium text-mutedInk hover:bg-canvas hover:text-ink"
              >
                <RotateCcw className="h-3.5 w-3.5" /> New Request
              </button>
            )}
          </div>
        </div>

        {/* Workflow Stepper Navigation */}
        <nav
          aria-label="Workflow Steps"
          className="mx-auto flex max-w-7xl gap-1.5 overflow-x-auto px-4 pb-3 sm:px-6"
        >
          {navTabs.map((tab) => {
            const Icon = tab.icon;
            const disabled = Boolean(tab.requiresAnalysis && !analysis);
            const active = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                type="button"
                disabled={disabled}
                onClick={() => navigateToTab(tab.id)}
                className={`inline-flex shrink-0 items-center gap-1.5 rounded-xl px-3.5 py-2 text-xs font-semibold transition ${
                  active
                    ? 'bg-ink text-white shadow-sm'
                    : disabled
                      ? 'cursor-not-allowed text-mutedInk/45'
                      : 'border border-transparent bg-canvas text-mutedInk hover:border-stoneBorder hover:text-ink'
                }`}
              >
                <Icon className="h-3.5 w-3.5" />
                <span>{tab.label}</span>
                {tab.badge !== undefined && !disabled && (
                  <span
                    className={`rounded-full px-1.5 py-0.5 text-[10px] ${
                      active ? 'bg-white/20 text-white' : 'bg-stoneBorder/70 text-ink'
                    }`}
                  >
                    {tab.badge}
                  </span>
                )}
              </button>
            );
          })}
        </nav>
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl px-4 py-6 sm:px-6">
        {apiWakingSlowly && apiBootstrapping && (
          <div className="mb-5 flex items-center gap-2.5 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-xs text-amber-950">
            <Loader2 className="h-4 w-4 shrink-0 animate-spin text-amber-700" />
            <div>
              <span className="font-semibold">Waking hosted backend server...</span> Render free-tier cold starts typically take 20–50 seconds on the first visit. You can already paste your request below.
            </div>
          </div>
        )}

        {apiOffline && (
          <div className="mb-5 flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-rose-200 bg-rose-50 p-4 text-xs text-rose-900">
            <div className="flex items-start gap-2.5">
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-700" />
              <div>
                <span className="font-semibold">Backend API did not respond in time.</span> If the hosted Render service is finishing a cold start, click Retry Connection.
              </div>
            </div>
            <button
              type="button"
              onClick={loadBackendBootstrap}
              className="rounded-lg border border-rose-300 bg-white px-3 py-1.5 font-semibold text-rose-900 hover:bg-rose-100"
            >
              Retry Connection
            </button>
          </div>
        )}

        {activeTab === 'input' && (
          <div className="space-y-6">
            {/* Value Clarity Strip for First-Time Judges */}
            <div className="grid gap-3 md:grid-cols-3">
              <div className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-olive-dark">
                  Step 1 · Expose Ambiguity
                </div>
                <p className="mt-1 text-xs leading-relaxed text-mutedInk">
                  Separates <strong className="text-ink">Confirmed</strong> evidence from{' '}
                  <strong className="text-ink">Unclear</strong> phrases and{' '}
                  <strong className="text-ink">Missing</strong> decisions—never fabricating quotes.
                </p>
              </div>
              <div className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-olive-dark">
                  Step 2 · Compare & Prioritize
                </div>
                <p className="mt-1 text-xs leading-relaxed text-mutedInk">
                  <strong className="text-ink">Interpretation Lab</strong> contrasts plausible meanings while{' '}
                  <strong className="text-ink">Risk Radar</strong> ranks what must be clarified first.
                </p>
              </div>
              <div className="rounded-2xl border border-stoneBorder bg-surface p-4 shadow-sm">
                <div className="text-[11px] font-semibold uppercase tracking-wide text-olive-dark">
                  Step 3 · Lock & Guard Scope
                </div>
                <p className="mt-1 text-xs leading-relaxed text-mutedInk">
                  Builds an editable brief marking unresolved items{' '}
                  <strong className="text-ink">"To be confirmed"</strong>, then checks follow-up messages with{' '}
                  <strong className="text-ink">Scope Guard</strong>.
                </p>
              </div>
            </div>

            <div className="grid gap-6 lg:grid-cols-12">
              {/* Left: Paste Request Input */}
              <div className="space-y-4 lg:col-span-8">
                <div className="rounded-2xl border border-stoneBorder bg-surface p-6 shadow-sm">
                  <div className="flex flex-wrap items-start justify-between gap-2">
                    <div>
                      <span className="inline-flex items-center gap-1 rounded-full bg-olive-light px-2.5 py-0.5 text-[11px] font-semibold uppercase tracking-wide text-olive-dark">
                        Expectation Alignment Engine
                      </span>
                      <h1 className="mt-2 font-serif text-3xl text-ink">
                        Make the unspoken part of the brief visible.
                      </h1>
                      <p className="mt-1 text-sm text-mutedInk">
                        Paste an informal client email or message below—or select a demo request on the right—to inspect requirements, interpretations, risks, and client questions before work begins.
                      </p>
                    </div>
                  </div>

                  <div className="mt-5">
                    <div className="mb-2 flex items-center justify-between">
                      <label
                        htmlFor="client-request-input"
                        className="text-xs font-semibold uppercase tracking-wide text-mutedInk"
                      >
                        Client Project Request
                      </label>
                      <span
                        className={`font-mono text-xs ${
                          trimmedReqLength > 15000 ? 'text-rose-700 font-semibold' : 'text-mutedInk'
                        }`}
                      >
                        {trimmedReqLength} / 15,000 chars
                      </span>
                    </div>
                    <textarea
                      id="client-request-input"
                      value={requestText}
                      onChange={(e) => {
                        setRequestText(e.target.value);
                        if (analyzeError) setAnalyzeError(null);
                        if (selectedSampleId) setSelectedSampleId(null);
                      }}
                      rows={8}
                      placeholder="Paste a client email, WhatsApp/Slack message, or discovery note here — or pick a sample request on the right..."
                      className="w-full rounded-2xl border border-stoneBorder bg-canvas/80 p-4 text-sm leading-relaxed text-ink focus:border-olive focus:outline-none"
                    />
                  </div>

                  {slowAnalyzeNotice && analyzing && (
                    <div className="mt-3 flex items-center gap-2 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2.5 text-xs text-amber-950">
                      <Loader2 className="h-4 w-4 shrink-0 animate-spin text-amber-700" />
                      <span>
                        Still waiting on the backend (Render free-tier cold starts can take 20–50s). Please keep this tab open—duplicate submissions are disabled.
                      </span>
                    </div>
                  )}

                  {analyzeError && (
                    <div className="mt-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-rose-200 bg-rose-50 px-3.5 py-2.5 text-xs text-rose-800">
                      <div className="flex items-center gap-2">
                        <AlertCircle className="h-4 w-4 shrink-0" />
                        <span>{analyzeError}</span>
                      </div>
                      {trimmedReqLength >= 15 && !analyzing && (
                        <button
                          type="button"
                          onClick={handleAnalyze}
                          className="rounded-lg border border-rose-300 bg-white px-2.5 py-1 font-semibold text-rose-900 hover:bg-rose-100"
                        >
                          Retry Analysis
                        </button>
                      )}
                    </div>
                  )}

                  <div className="mt-4 flex flex-wrap items-center justify-between gap-3">
                    <label className="inline-flex cursor-pointer items-center gap-2 text-xs text-mutedInk">
                      <input
                        type="checkbox"
                        checked={useDemo}
                        onChange={(e) => setUseDemo(e.target.checked)}
                        className="h-4 w-4 rounded border-stoneBorder accent-olive"
                      />
                      <span>
                        Run in <strong className="text-ink">Demo Mode</strong> (deterministic, works without an API key)
                      </span>
                    </label>

                    <div className="flex items-center gap-2">
                      {analysis && (
                        <button
                          type="button"
                          onClick={() => navigateToTab('analysis', true)}
                          className="rounded-xl border border-stoneBorder bg-canvas px-4 py-2.5 text-xs font-semibold text-ink hover:bg-olive-light/50"
                        >
                          Resume Last Analysis →
                        </button>
                      )}
                      <button
                        type="button"
                        onClick={handleAnalyze}
                        disabled={analyzing}
                        className="inline-flex items-center gap-2 rounded-xl bg-ink px-5 py-2.5 text-sm font-semibold text-white shadow-sm transition hover:bg-ink/90 disabled:opacity-50"
                      >
                        {analyzing ? (
                          <>
                            <Loader2 className="h-4 w-4 animate-spin" /> Analyzing Request...
                          </>
                        ) : (
                          <>
                            <Sparkles className="h-4 w-4" /> Analyze Request
                          </>
                        )}
                      </button>
                    </div>
                  </div>
                </div>

                {/* Thesis / Safeguard Footer Card */}
                <div className="rounded-2xl border border-stoneBorder bg-surface/80 p-4 text-xs text-mutedInk">
                  <strong className="text-ink">Product Thesis:</strong> A requirement is not fully
                  understood just because it has been extracted. It is understood when the people
                  involved agree on what it means. BriefReady never marks AI suggestions as client-approved.
                </div>
              </div>

              {/* Right: Curated Sample Requests for Judges */}
              <div className="space-y-3 lg:col-span-4">
                <div className="rounded-2xl border border-stoneBorder bg-surface p-5 shadow-sm">
                  <h2 className="text-sm font-semibold text-ink">Try a Sample Client Request</h2>
                  <p className="mt-1 text-xs text-mutedInk">
                    Click any scenario below to populate the request editor and sample follow-up message.
                  </p>

                  {samples.length === 0 ? (
                    <div className="mt-4 rounded-xl border border-dashed border-stoneBorder bg-canvas p-4 text-xs text-mutedInk">
                      {apiBootstrapping ? (
                        <span className="inline-flex items-center gap-2">
                          <Loader2 className="h-3.5 w-3.5 animate-spin text-olive" />
                          Loading sample requests from API...
                        </span>
                      ) : (
                        'Sample requests load automatically once connected to the BriefReady API. You can still paste any custom text on the left.'
                      )}
                    </div>
                  ) : (
                    <div className="mt-4 space-y-3">
                      {samples.map((s) => {
                        const active = selectedSampleId === s.id;
                        return (
                          <button
                            key={s.id}
                            type="button"
                            onClick={() => handleLoadSample(s)}
                            className={`w-full rounded-xl border p-3.5 text-left transition ${
                              active
                                ? 'border-olive bg-olive-light/60'
                                : 'border-stoneBorder bg-canvas/70 hover:border-olive/50 hover:bg-canvas'
                            }`}
                          >
                            <div className="text-[11px] font-semibold uppercase tracking-wide text-olive-dark">
                              {s.tag}
                            </div>
                            <div className="mt-1 text-sm font-semibold text-ink">{s.title}</div>
                            <p className="mt-1 text-xs leading-relaxed text-mutedInk">{s.summary}</p>
                          </button>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            </div>
          </div>
        )}

        {analysis && activeTab !== 'input' && (
          <div className="grid gap-6 lg:grid-cols-12">
            <div className={showSplitSource ? 'lg:col-span-8' : 'lg:col-span-12'}>
              {activeTab === 'analysis' && (
                <AnalysisView
                  analysis={analysis}
                  requirements={requirements}
                  onUpdateRequirement={handleUpdateRequirement}
                  onHighlightQuote={setHighlightedQuote}
                  onOpenLabForRequirement={(reqId) => {
                    setFocusedReqId(reqId);
                    navigateToTab('lab');
                  }}
                  onGoToQuestions={() => navigateToTab('questions')}
                />
              )}

              {activeTab === 'lab' && (
                <InterpretationLabView
                  labItems={labItems}
                  requirements={requirements}
                  focusedReqId={focusedReqId}
                  onSelectInterpretation={handleSelectInterpretation}
                  onMarkAwaitingConfirmation={handleMarkAwaitingConfirmation}
                  onResetInterpretation={handleResetInterpretation}
                  onHighlightQuote={setHighlightedQuote}
                />
              )}

              {activeTab === 'questions' && (
                <QuestionsView
                  questions={questions}
                  requirements={requirements}
                  projectTitle={projectTitle}
                  onUpdateQuestion={handleUpdateQuestion}
                  onHighlightQuote={setHighlightedQuote}
                />
              )}

              {activeTab === 'brief' && (
                <BriefView
                  brief={brief}
                  projectTitle={projectTitle}
                  clientName={clientName}
                  preparedBy={preparedBy}
                  customNotes={customNotes}
                  loading={briefLoading}
                  onChangeMeta={(patch) => {
                    if (patch.projectTitle !== undefined) setProjectTitle(patch.projectTitle);
                    if (patch.clientName !== undefined) setClientName(patch.clientName);
                    if (patch.preparedBy !== undefined) setPreparedBy(patch.preparedBy);
                    if (patch.customNotes !== undefined) setCustomNotes(patch.customNotes);
                  }}
                  onRegenerate={() =>
                    syncBriefFromState(
                      requirements,
                      labItems,
                      projectTitle,
                      clientName,
                      preparedBy,
                      customNotes,
                      analysis.original_text
                    )
                  }
                  onOpenScopeGuard={() => navigateToTab('scope-guard')}
                />
              )}

              {activeTab === 'scope-guard' && (
                <ScopeGuardView
                  followUpText={followUpText}
                  sampleFollowUp={activeSample?.follow_up_example}
                  brief={brief}
                  result={scopeResult}
                  loading={scopeLoading}
                  error={scopeError}
                  onChangeText={(val) => {
                    setFollowUpText(val);
                    if (scopeError) setScopeError(null);
                  }}
                  onCompare={handleScopeCompare}
                />
              )}
            </div>

            {showSplitSource && (
              <div className="no-print lg:col-span-4">
                <SourcePanel
                  originalText={analysis.original_text}
                  highlightedQuote={highlightedQuote}
                />
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  );
}
