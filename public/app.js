// ==========================================
// APP STATE & STORAGE CONFIGURATION (MILLIE)
// ==========================================

const state = {
  activeTab: 'landing',          // Default to premium startup landing page on launch
  theme: 'emerald-dark',
  aiProvider: 'openrouter',
  apiKey: '',
  chatModel: 'openai/gpt-4o-mini',
  embedModel: 'google/gemini-embedding-001',
  telegramToken: '',
  activeTelegramChannel: null,
  tgChannels: [],
  generatedDraftContent: null, // stores latest generated post/carousel/thread
};

// Restore state from LocalStorage on launch
function loadStateFromStorage() {
  const savedState = localStorage.getItem('millie_app_state');
  if (savedState) {
    try {
      const parsed = JSON.parse(savedState);
      Object.assign(state, parsed);
    } catch (e) {
      console.error('Failed to parse saved state:', e);
    }
  }
  
  // Set theme class on body
  document.body.className = `theme-${state.theme}`;
}

function saveStateToStorage() {
  localStorage.setItem('millie_app_state', JSON.stringify(state));
}

// ==========================================
// DOM SELECTORS
// ==========================================

const elements = {
  // Navigation
  navItems: document.querySelectorAll('.nav-item, .bottom-nav-item'),
  panes: document.querySelectorAll('.pane'),
  screenTitleText: document.getElementById('screen-title-text'),
  screenSubtitleText: document.getElementById('screen-subtitle-text'),
  activeThemePill: document.getElementById('active-theme-pill'),
  
  // Landing Actions
  btnEnterWorkspace: document.getElementById('btn-enter-workspace'),
  btnEnterWorkspaceCta: document.getElementById('btn-enter-workspace-cta'),
  brandDiv: document.querySelector('.brand'),

  // Settings Panel
  settingsProvider: document.getElementById('settings-provider'),
  settingsApiKey: document.getElementById('settings-api-key'),
  settingsChatModel: document.getElementById('settings-chat-model'),
  settingsEmbedModel: document.getElementById('settings-embed-model'),
  btnSaveAiSettings: document.getElementById('btn-save-ai-settings'),
  settingsTgToken: document.getElementById('settings-tg-token'),
  settingsTgChatId: document.getElementById('settings-tg-chat-id'),
  settingsTgName: document.getElementById('settings-tg-name'),
  settingsTgType: document.getElementById('settings-tg-type'),
  btnConnectTelegram: document.getElementById('btn-connect-telegram'),
  tgChannelsListContainer: document.getElementById('tg-channels-list-container'),
  themeSelectButtons: document.querySelectorAll('.theme-select-btn'),

  // Knowledge Library Panel
  dropZoneFile: document.getElementById('drop-zone-file'),
  ingestFileInput: document.getElementById('ingest-file-input'),
  ingestLink: document.getElementById('ingest-link'),
  btnIngestLink: document.getElementById('btn-ingest-link'),
  bookmarksSyncJson: document.getElementById('bookmarks-sync-json'),
  btnBookmarksSync: document.getElementById('btn-bookmarks-sync'),
  librarySearchInput: document.getElementById('library-search-input'),
  btnSearchQuery: document.getElementById('btn-search-query'),
  searchModeText: document.getElementById('search-mode-text'),
  knowledgeFeedContainer: document.getElementById('knowledge-feed-container'),

  // Telegram Studio Panel
  studioPrompt: document.getElementById('studio-prompt'),
  studioType: document.getElementById('studio-type'),
  btnStudioGenerate: document.getElementById('btn-studio-generate'),
  telegramPreviewBody: document.getElementById('telegram-preview-body'),
  btnTgPublish: document.getElementById('btn-tg-publish'),
  btnTgQueue: document.getElementById('btn-tg-queue'),
  btnTgScheduleModal: document.getElementById('btn-tg-schedule-modal'),

  // Content Generator Panel
  genTopic: document.getElementById('gen-topic'),
  genStyle: document.getElementById('gen-style'),
  btnGenGrounded: document.getElementById('btn-gen-grounded'),
  genOutputBox: document.getElementById('gen-output-box'),
  genOutputContent: document.getElementById('gen-output-content'),
  btnCopyGen: document.getElementById('btn-copy-gen'),

  // Scheduler Panel
  queueCountBadge: document.getElementById('queue-count-badge'),
  schedulerTimeline: document.getElementById('scheduler-timeline'),

  // Scheduler Modal Dialog
  schedulePostModal: document.getElementById('schedule-post-modal'),
  scheduleTimeInput: document.getElementById('schedule-time-input'),
  btnModalCancel: document.getElementById('btn-modal-cancel'),
  btnModalConfirm: document.getElementById('btn-modal-confirm'),
};

// ==========================================
// TABS NAV LOGIC
// ==========================================

function initTabNavigation() {
  elements.navItems.forEach(item => {
    item.addEventListener('click', () => {
      const tabId = item.getAttribute('data-tab');
      switchTab(tabId);
    });
  });

  // Enter Workspace actions
  if (elements.btnEnterWorkspace) {
    elements.btnEnterWorkspace.addEventListener('click', () => switchTab('library'));
  }
  if (elements.btnEnterWorkspaceCta) {
    elements.btnEnterWorkspaceCta.addEventListener('click', () => switchTab('library'));
  }
  if (elements.brandDiv) {
    elements.brandDiv.addEventListener('click', () => switchTab('landing'));
  }
}

function switchTab(tabId) {
  state.activeTab = tabId;
  saveStateToStorage();

  // Highlight Nav triggers
  elements.navItems.forEach(nav => {
    if (nav.getAttribute('data-tab') === tabId) {
      nav.classList.add('active');
    } else {
      nav.classList.remove('active');
    }
  });

  // Switch display panes
  elements.panes.forEach(pane => {
    if (pane.id === `pane-${tabId}`) {
      pane.classList.add('active');
    } else {
      pane.classList.remove('active');
    }
  });

  // Update Top header texts (MILLIE Rebranded)
  const titles = {
    landing: { title: 'Welcome to MILLIE', sub: 'Capture. Understand. Publish. AI-powered creator second brain.' },
    library: { title: 'Knowledge Library', sub: 'Analyze documents, screenshots, and bookmarks in SQLite' },
    studio: { title: 'Telegram Studio', sub: 'Assemble publish-ready channel assets using saved concepts' },
    generator: { title: 'Creator Content Generator', sub: 'Generate grounded newsletters, Twitter threads, or scripts' },
    scheduler: { title: 'Distribution Posting Queue', sub: 'Approve queued items and track automated releases' },
    settings: { title: 'App Configuration Settings', sub: 'Configure AI credentials, connected bots, and workspace themes' }
  };

  if (titles[tabId]) {
    elements.screenTitleText.textContent = titles[tabId].title;
    elements.screenSubtitleText.textContent = titles[tabId].sub;
  }

  // Trigger page specific loader logic
  if (tabId === 'library') {
    loadLibraryItems();
  } else if (tabId === 'scheduler') {
    loadSchedulerQueue();
  } else if (tabId === 'settings') {
    loadTelegramChannels();
  }
}

// ==========================================
// KNOWLEDGE LIBRARY INGEST & RETRIEVAL LOGIC
// ==========================================

async function loadLibraryItems() {
  elements.knowledgeFeedContainer.innerHTML = `
    <div class="loading-state">
      <span class="spinner"></span>
      <p>Retrieving MILLIE items...</p>
    </div>
  `;

  try {
    const res = await fetch('/api/library');
    const data = await res.json();
    if (data.ok) {
      renderKnowledgeFeed(data.items);
    } else {
      elements.knowledgeFeedContainer.innerHTML = `<p class="muted">Failed to load: ${data.error || 'Server error'}</p>`;
    }
  } catch (e) {
    elements.knowledgeFeedContainer.innerHTML = `<p class="muted">Connection failed: Make sure the local server is running.</p>`;
  }
}

function renderKnowledgeFeed(items) {
  if (!items || items.length === 0) {
    elements.knowledgeFeedContainer.innerHTML = `
      <div class="loading-state" style="padding: 60px 20px;">
        <svg class="drop-icon-svg" style="width: 32px; height: 32px; margin-bottom: 12px;" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M22 19a2 2 0 0 1-2 2H4a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5l2 3h9a2 2 0 0 1 2 2z"></path>
        </svg>
        <p style="font-family: var(--font-serif); font-size: 1.15rem; font-weight: 500; color: var(--primary);">No captured knowledge assets yet</p>
        <p class="muted" style="font-size: 0.85rem; max-width: 320px; text-align: center; margin-top: 4px;">Drag screenshots, upload documents, or synchronize browser bookmark exports in the left panel to populate your library.</p>
      </div>
    `;
    return;
  }

  elements.knowledgeFeedContainer.innerHTML = '';
  items.forEach(item => {
    const card = document.createElement('div');
    card.className = 'knowledge-item-card';
    
    let iconSvg = '';
    if (item.type === 'bookmark') {
      iconSvg = `<svg class="item-type-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M19 21l-7-5-7 5V5a2 2 0 0 1 2-2h10a2 2 0 0 1 2 2z"></path></svg>`;
    } else if (item.type === 'image' || item.type === 'screenshot') {
      iconSvg = `<svg class="item-type-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="3" y="3" width="18" height="18" rx="2" ry="2"></rect><circle cx="8.5" cy="8.5" r="1.5"></circle><polyline points="21 15 16 10 5 21"></polyline></svg>`;
    } else if (item.type === 'pdf') {
      iconSvg = `<svg class="item-type-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline><line x1="16" y1="13" x2="8" y2="13"></line><line x1="16" y1="17" x2="8" y2="17"></line></svg>`;
    } else if (item.type === 'instagram') {
      iconSvg = `<svg class="item-type-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><rect x="2" y="2" width="20" height="20" rx="5" ry="5"></rect><path d="M16 11.37A4 4 0 1 1 12.63 8 4 4 0 0 1 16 11.37z"></path><line x1="17.5" y1="6.5" x2="17.51" y2="6.5"></line></svg>`;
    } else if (item.type === 'telegram_forward') {
      iconSvg = `<svg class="item-type-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><line x1="22" y1="2" x2="11" y2="13"></line><polygon points="22 2 15 22 11 13 2 9 22 2"></polygon></svg>`;
    } else {
      iconSvg = `<svg class="item-type-icon-svg" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"></path><polyline points="14 2 14 8 20 8"></polyline></svg>`;
    }

    const formattedDate = new Date(item.created_at).toLocaleString();
    
    card.innerHTML = `
      <div class="item-meta">
        <div class="item-info">
          <span class="item-type-icon-wrapper" style="display: inline-flex; align-items: center; justify-content: center; width: 24px; height: 24px; color: var(--accent);">${iconSvg}</span>
          <strong style="font-family: var(--font-serif); font-size: 1.15rem; font-weight: 500; color: var(--primary);">${item.title || 'Untitled Asset'}</strong>
          <span class="pill" style="font-size: 0.65rem;">${item.type}</span>
        </div>
        <span class="muted" style="font-size: 0.8rem;">${formattedDate}</span>
      </div>
      <div class="item-content">${escapeHtml(item.text)}</div>
      <div class="item-actions">
        <button class="danger ghost btn-delete-item" data-db-id="${item.db_id}" style="padding: 5px 10px; min-height: 28px; font-size: 0.78rem; font-weight: 600;">Delete Asset</button>
      </div>
    `;
    elements.knowledgeFeedContainer.appendChild(card);
  });

  // Bind Delete buttons
  document.querySelectorAll('.btn-delete-item').forEach(btn => {
    btn.addEventListener('click', async (e) => {
      const dbId = btn.getAttribute('data-db-id');
      if (confirm('Delete this asset from MILLIE permanently?')) {
        const res = await fetch(`/api/library/${dbId}`, { method: 'DELETE' });
        const resData = await res.json();
        if (resData.ok) {
          loadLibraryItems();
        }
      }
    });
  });
}

// Ingest custom screenshot / file
function initFileInputIngest() {
  elements.dropZoneFile.addEventListener('click', () => {
    elements.ingestFileInput.click();
  });

  elements.ingestFileInput.addEventListener('change', async () => {
    const file = elements.ingestFileInput.files[0];
    if (!file) return;
    await uploadFileToIngest(file);
  });

  // Drag and Drop
  elements.dropZoneFile.addEventListener('dragover', (e) => {
    e.preventDefault();
    elements.dropZoneFile.style.borderColor = 'var(--primary)';
  });

  elements.dropZoneFile.addEventListener('dragleave', () => {
    elements.dropZoneFile.style.borderColor = 'var(--border)';
  });

  elements.dropZoneFile.addEventListener('drop', async (e) => {
    e.preventDefault();
    elements.dropZoneFile.style.borderColor = 'var(--border)';
    const file = e.dataTransfer.files[0];
    if (file) {
      await uploadFileToIngest(file);
    }
  });
}

async function uploadFileToIngest(file) {
  const pTag = elements.dropZoneFile.querySelector('p');
  const oldText = pTag.textContent;
  pTag.textContent = 'Uploading & running OCR...';
  
  const formData = new FormData();
  formData.append('file', file);
  formData.append('source_type', file.type.includes('pdf') ? 'pdf' : 'screenshot');
  formData.append('provider', state.aiProvider);
  formData.append('api_key', state.apiKey);
  formData.append('model', state.embedModel);

  try {
    const res = await fetch('/api/ingest', {
      method: 'POST',
      body: formData
    });
    const data = await res.json();
    if (data.ok) {
      alert(`Asset successfully ingested: "${data.title}"! Text processed via OCR.`);
      loadLibraryItems();
    } else {
      alert(`Ingestion failed: ${data.detail || 'Internal OCR parsing error'}`);
    }
  } catch (e) {
    alert(`Upload failed: ${e.message}`);
  } finally {
    pTag.textContent = oldText;
  }
}

// Ingest Instagram links
elements.btnIngestLink.addEventListener('click', async () => {
  const link = elements.ingestLink.value.trim();
  if (!link) return;

  elements.btnIngestLink.disabled = true;
  elements.btnIngestLink.textContent = 'Ingesting...';

  const formData = new FormData();
  formData.append('source_type', 'instagram');
  formData.append('source_url', link);
  formData.append('provider', state.aiProvider);
  formData.append('api_key', state.apiKey);
  formData.append('model', state.embedModel);

  try {
    const res = await fetch('/api/ingest', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.ok) {
      alert('Instagram post url successfully saved to Second Brain!');
      elements.ingestLink.value = '';
      loadLibraryItems();
    } else {
      alert('Ingest error: ' + data.detail);
    }
  } catch (e) {
    alert('Ingest URL failed: ' + e.message);
  } finally {
    elements.btnIngestLink.disabled = false;
    elements.btnIngestLink.textContent = 'Ingest';
  }
});

// Bookmark simulated sync (JSON dump import)
elements.btnBookmarksSync.addEventListener('click', async () => {
  const rawJson = elements.bookmarksSyncJson.value.trim();
  if (!rawJson) return;

  try {
    const bookmarks = JSON.parse(rawJson);
    if (!Array.isArray(bookmarks)) {
      alert('Bookmark sync expects a valid JSON list of bookmarks.');
      return;
    }

    elements.btnBookmarksSync.disabled = true;
    elements.btnBookmarksSync.textContent = 'Syncing...';

    const res = await fetch('/api/sync-bookmarks', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(bookmarks)
    });
    const data = await res.json();
    if (data.ok) {
      alert(`Successfully synchronized ${data.added} new bookmarks into MILLIE!`);
      elements.bookmarksSyncJson.value = '';
      loadLibraryItems();
    } else {
      alert('Sync failed: ' + data.error);
    }
  } catch (e) {
    alert('Invalid JSON syntax: ' + e.message);
  } finally {
    elements.btnBookmarksSync.disabled = false;
    elements.btnBookmarksSync.textContent = 'Sync Assets';
  }
});

// AI Search Queries Grounding
elements.btnSearchQuery.addEventListener('click', async () => {
  const query = elements.librarySearchInput.value.trim();
  if (!query) {
    loadLibraryItems();
    elements.searchModeText.textContent = 'Showing all assets in Library';
    return;
  }

  elements.btnSearchQuery.disabled = true;
  elements.btnSearchQuery.textContent = 'Asking...';

  const formData = new FormData();
  formData.append('query', query);
  formData.append('provider', state.aiProvider);
  formData.append('api_key', state.apiKey);
  formData.append('model', state.embedModel);

  try {
    const res = await fetch('/api/search', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.ok) {
      elements.searchModeText.textContent = `AI Grounded search results (Mode: ${data.mode})`;
      renderKnowledgeFeed(data.items);
    }
  } catch (e) {
    alert('AI search failed: ' + e.message);
  } finally {
    elements.btnSearchQuery.disabled = false;
    elements.btnSearchQuery.textContent = 'Ask Brain';
  }
});

// ==========================================
// TELEGRAM STUDIO GENERATOR LOGIC
// ==========================================

elements.btnStudioGenerate.addEventListener('click', async () => {
  const prompt = elements.studioPrompt.value.trim();
  if (!prompt) return;

  elements.btnStudioGenerate.disabled = true;
  elements.btnStudioGenerate.textContent = 'MILLIE AI generating...';
  
  elements.telegramPreviewBody.innerHTML = `
    <div class="loading-state">
      <span class="spinner"></span>
      <p style="color: #fff;">Retrieving knowledge vector data & drafting...</p>
    </div>
  `;

  const formData = new FormData();
  formData.append('prompt', prompt);
  formData.append('type', elements.studioType.value);
  formData.append('provider', state.aiProvider);
  formData.append('api_key', state.apiKey);
  formData.append('model', state.chatModel);

  try {
    const res = await fetch('/api/telegram/generate', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.ok) {
      state.generatedDraftContent = data.content;
      
      // Render in bubble preview
      elements.telegramPreviewBody.innerHTML = `
        <div class="tg-bubble-received">
          <p>${escapeHtml(data.content).replace(/\n/g, '<br>')}</p>
        </div>
      `;
    } else {
      elements.telegramPreviewBody.innerHTML = `
        <div class="tg-bubble-received" style="background-color: var(--danger); color: #fff; border-color: var(--danger);">
          <p>Failed to generate draft: ${data.detail || 'Internal LLM error'}</p>
        </div>
      `;
    }
  } catch (e) {
    elements.telegramPreviewBody.innerHTML = `
      <div class="tg-bubble-received" style="background-color: var(--danger); color: #fff; border-color: var(--danger);">
        <p>API endpoint communication failed: ${e.message}</p>
      </div>
    `;
  } finally {
    elements.btnStudioGenerate.disabled = false;
    elements.btnStudioGenerate.textContent = 'Generate Draft';
  }
});

// Direct Publish to Telegram
elements.btnTgPublish.addEventListener('click', async () => {
  if (!state.generatedDraftContent) {
    alert('Please generate a content draft first.');
    return;
  }
  if (!state.activeTelegramChannel) {
    alert('Please connect a Telegram Bot and select your active channel in Settings.');
    switchTab('settings');
    return;
  }

  elements.btnTgPublish.disabled = true;
  elements.btnTgPublish.textContent = 'Publishing...';

  const formData = new FormData();
  formData.append('content', state.generatedDraftContent);
  formData.append('channel_id', state.activeTelegramChannel);
  formData.append('bot_token', state.telegramToken);

  try {
    const res = await fetch('/api/telegram/publish', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.ok) {
      alert('Content successfully published to Telegram live!');
    } else {
      alert('Failed to publish: ' + data.detail);
    }
  } catch (e) {
    alert('Error: ' + e.message);
  } finally {
    elements.btnTgPublish.disabled = false;
    elements.btnTgPublish.textContent = 'Publish Directly';
  }
});

// Add to Queue
elements.btnTgQueue.addEventListener('click', async () => {
  if (!state.generatedDraftContent) {
    alert('Please generate a content draft first.');
    return;
  }
  if (!state.activeTelegramChannel) {
    alert('Please select an active Telegram channel in Settings.');
    return;
  }

  elements.btnTgQueue.disabled = true;

  const formData = new FormData();
  formData.append('content', state.generatedDraftContent);
  formData.append('channel_id', state.activeTelegramChannel);
  formData.append('status', 'pending_approval'); // Manual review queue default

  try {
    const res = await fetch('/api/telegram/queue', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.ok) {
      alert('Draft successfully added to Posting Queue! Manage approvals under Scheduler Queue.');
      state.generatedDraftContent = null;
      elements.telegramPreviewBody.innerHTML = `
        <div class="tg-bubble-received">
          <p class="muted">Queue draft successfully added.</p>
        </div>
      `;
    }
  } catch (e) {
    alert('Queue failed: ' + e.message);
  } finally {
    elements.btnTgQueue.disabled = false;
  }
});

// Schedule post modal trigger
elements.btnTgScheduleModal.addEventListener('click', () => {
  if (!state.generatedDraftContent) {
    alert('Please generate a content draft first.');
    return;
  }
  if (!state.activeTelegramChannel) {
    alert('Select active channel first.');
    return;
  }
  elements.schedulePostModal.classList.remove('hidden');
});

elements.btnModalCancel.addEventListener('click', () => {
  elements.schedulePostModal.classList.add('hidden');
});

elements.btnModalConfirm.addEventListener('click', async () => {
  const datetimeVal = elements.scheduleTimeInput.value;
  if (!datetimeVal) {
    alert('Select target release datetime.');
    return;
  }

  elements.btnModalConfirm.disabled = true;
  elements.btnModalConfirm.textContent = 'Scheduling...';

  const formData = new FormData();
  formData.append('content', state.generatedDraftContent);
  formData.append('channel_id', state.activeTelegramChannel);
  formData.append('post_at', new Date(datetimeVal).toISOString());
  formData.append('bot_token', state.telegramToken);

  try {
    const res = await fetch('/api/telegram/schedule', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.ok) {
      alert(`Content successfully scheduled to publish at: ${datetimeVal}`);
      elements.schedulePostModal.classList.add('hidden');
      state.generatedDraftContent = null;
      elements.telegramPreviewBody.innerHTML = `
        <div class="tg-bubble-received">
          <p class="muted">Post scheduled. Ready for next prompt.</p>
        </div>
      `;
    }
  } catch (e) {
    alert('Scheduling failed: ' + e.message);
  } finally {
    elements.btnModalConfirm.disabled = false;
    elements.btnModalConfirm.textContent = 'Confirm Schedule';
  }
});

// ==========================================
// 3. CONTENT GENERATOR LOGIC
// ==========================================

elements.btnGenGrounded.addEventListener('click', async () => {
  const topic = elements.genTopic.value.trim();
  if (!topic) return;

  elements.btnGenGrounded.disabled = true;
  elements.btnGenGrounded.textContent = 'Generating grounded asset...';
  
  elements.genOutputBox.classList.remove('hidden');
  elements.genOutputContent.innerHTML = 'MILLIE Second Brain retrieving memories and drafting...';

  const formData = new FormData();
  formData.append('prompt', `Write an exceptional grounded ${elements.genStyle.value} based on my saved concepts about: ${topic}. Make it highly professional and engaging.`);
  formData.append('type', 'post');
  formData.append('provider', state.aiProvider);
  formData.append('api_key', state.apiKey);
  formData.append('model', state.chatModel);

  try {
    const res = await fetch('/api/telegram/generate', { method: 'POST', body: formData });
    const data = await res.json();
    if (data.ok) {
      elements.genOutputContent.textContent = data.content;
    } else {
      elements.genOutputContent.textContent = 'Generation failed: ' + data.detail;
    }
  } catch (e) {
    elements.genOutputContent.textContent = 'Error: ' + e.message;
  } finally {
    elements.btnGenGrounded.disabled = false;
    elements.btnGenGrounded.textContent = 'Assemble Grounded Draft';
  }
});

elements.btnCopyGen.addEventListener('click', () => {
  const text = elements.genOutputContent.textContent;
  if (!text) return;
  
  navigator.clipboard.writeText(text).then(() => {
    alert('Copy successful!');
  }).catch(() => {
    alert('Clipboard access blocked. Copy the text manually.');
  });
});

// ==========================================
// 4. SCHEDULER QUEUE PANEL LOGIC
// ==========================================

async function loadSchedulerQueue() {
  elements.schedulerTimeline.innerHTML = `
    <div class="loading-state">
      <span class="spinner"></span>
      <p>Fetching scheduled queue...</p>
    </div>
  `;

  try {
    const res = await fetch('/api/telegram/queue');
    const data = await res.json();
    if (data.ok) {
      renderSchedulerQueue(data.queue);
    }
  } catch (e) {
    elements.schedulerTimeline.innerHTML = `<p class="muted">Connection failed: ${e.message}</p>`;
  }
}

function renderSchedulerQueue(queue) {
  if (!queue || queue.length === 0) {
    elements.schedulerTimeline.innerHTML = `
      <div class="loading-state" style="padding: 40px 20px;">
        <p class="muted">No scheduled or queued posts yet.</p>
        <p class="muted" style="font-size: 0.8rem; margin-top: 4px;">Queue custom drafts inside Telegram Studio view.</p>
      </div>
    `;
    elements.queueCountBadge.textContent = '0 items';
    return;
  }

  elements.queueCountBadge.textContent = `${queue.filter(q => q.status !== 'posted').length} items pending`;
  elements.schedulerTimeline.innerHTML = '';
  
  queue.forEach(item => {
    const rowDiv = document.createElement('div');
    rowDiv.className = 'timeline-item';

    const formattedCreated = new Date(item.created_at).toLocaleDateString();
    
    let actionButtons = '';
    if (item.status === 'pending_approval') {
      actionButtons = `<button class="btn-approve-queue" data-id="${item.id}" style="padding: 5px 10px; min-height: 28px; font-size: 0.78rem; font-weight: 600;">Approve & Post</button>`;
    }

    const errorMsg = item.error ? `<div style="color: var(--danger); font-size: 0.8rem; margin-top: 4px;">Error: ${item.error}</div>` : '';
    const publishDate = item.published_at ? `<div class="muted" style="font-size: 0.78rem;">Posted: ${new Date(item.published_at).toLocaleString()}</div>` : '';

    rowDiv.innerHTML = `
      <div class="timeline-time-col">
        <strong style="font-family: var(--font-logo);">${formattedCreated}</strong>
        <span class="status-badge ${item.status}">${item.status.replace('_', ' ')}</span>
      </div>
      <div class="timeline-content-col">
        <div class="muted" style="font-size: 0.8rem;">Channel Output: ${item.channel_name}</div>
        <p style="white-space: pre-line; word-break: break-word; font-size: 0.92rem; color: var(--text-secondary);">${escapeHtml(item.content)}</p>
        ${publishDate}
        ${errorMsg}
        <div class="row" style="margin-top: 6px; justify-content: flex-end;">
          ${actionButtons}
          <button class="danger ghost btn-delete-queue" data-id="${item.id}" style="padding: 5px 10px; min-height: 28px; font-size: 0.78rem; font-weight: 600;">Delete Item</button>
        </div>
      </div>
    `;
    elements.schedulerTimeline.appendChild(rowDiv);
  });

  // Bind Approve buttons
  document.querySelectorAll('.btn-approve-queue').forEach(btn => {
    btn.addEventListener('click', async () => {
      const id = btn.getAttribute('data-id');
      if (!state.telegramToken) {
        alert('Bot Token credentials missing. Map token in Settings.');
        switchTab('settings');
        return;
      }

      btn.disabled = true;
      btn.textContent = 'Posting...';

      const formData = new FormData();
      formData.append('bot_token', state.telegramToken);

      try {
        const res = await fetch(`/api/telegram/queue/${id}/approve`, { method: 'POST', body: formData });
        const resData = await res.json();
        if (resData.ok) {
          alert('Queue item successfully approved and published live!');
          loadSchedulerQueue();
        } else {
          alert('Approve failed: ' + resData.detail);
          loadSchedulerQueue();
        }
      } catch (e) {
        alert('Connection failed: ' + e.message);
        loadSchedulerQueue();
      }
    });
  });

  // Bind Delete buttons
  document.querySelectorAll('.btn-delete-queue').forEach(btn => {
    btn.addEventListener('click', async () => {
      const id = btn.getAttribute('data-id');
      if (confirm('Delete this item from posting queue?')) {
        const res = await fetch(`/api/telegram/queue/${id}`, { method: 'DELETE' });
        const data = await res.json();
        if (data.ok) {
          loadSchedulerQueue();
        }
      }
    });
  });
}

// ==========================================
// 5. SETTINGS PANEL LOGIC
// ==========================================

function initSettingsPanel() {
  // Sync initial inputs
  elements.settingsProvider.value = state.aiProvider;
  elements.settingsApiKey.value = state.apiKey;
  elements.settingsChatModel.value = state.chatModel;
  elements.settingsEmbedModel.value = state.embedModel;
  elements.settingsTgToken.value = state.telegramToken;

  // Save AI Settings
  elements.btnSaveAiSettings.addEventListener('click', () => {
    state.aiProvider = elements.settingsProvider.value;
    state.apiKey = elements.settingsApiKey.value.trim();
    state.chatModel = elements.settingsChatModel.value.trim();
    state.embedModel = elements.settingsEmbedModel.value.trim();
    saveStateToStorage();
    alert('AI configuration parameters updated successfully.');
  });

  // Save & Connect Telegram Bot
  elements.btnConnectTelegram.addEventListener('click', async () => {
    const token = elements.settingsTgToken.value.trim();
    const chat_id = elements.settingsTgChatId.value.trim();
    const name = elements.settingsTgName.value.trim();
    const type = elements.settingsTgType.value;

    if (!token || !chat_id || !name) {
      alert('All fields are required.');
      return;
    }

    elements.btnConnectTelegram.disabled = true;
    elements.btnConnectTelegram.textContent = 'Connecting...';

    // A. Sync Bot Token to FastAPI background worker config file
    const tokenForm = new FormData();
    tokenForm.append('bot_token', token);
    await fetch('/api/telegram/token', { method: 'POST', body: tokenForm });

    // B. Save channel connector
    const formData = new FormData();
    formData.append('bot_token', token);
    formData.append('chat_id', chat_id);
    formData.append('channel_name', name);
    formData.append('channel_type', type);

    try {
      const res = await fetch('/api/telegram/connect', { method: 'POST', body: formData });
      const data = await res.json();
      if (data.ok) {
        alert(data.message);
        state.telegramToken = token;
        saveStateToStorage();
        
        elements.settingsTgChatId.value = '';
        elements.settingsTgName.value = '';
        
        loadTelegramChannels();
      } else {
        alert('Connection failed: ' + data.detail);
      }
    } catch (e) {
      alert('Bot connect exception: ' + e.message);
    } finally {
      elements.btnConnectTelegram.disabled = false;
      elements.btnConnectTelegram.textContent = 'Connect & Save Bot';
    }
  });

  // Themes Logic
  elements.themeSelectButtons.forEach(btn => {
    btn.addEventListener('click', () => {
      const themeVal = btn.getAttribute('data-theme');
      state.theme = themeVal;
      saveStateToStorage();

      document.body.className = `theme-${themeVal}`;
      elements.activeThemePill.textContent = themeVal.replace('-', ' ');

      elements.themeSelectButtons.forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
    });
  });
}

// Load connected channels
async function loadTelegramChannels() {
  elements.tgChannelsListContainer.innerHTML = '<p class="muted">Loading channels...</p>';
  
  try {
    const res = await fetch('/api/telegram/channels');
    const data = await res.json();
    if (data.ok) {
      state.tgChannels = data.channels;
      
      if (data.channels.length === 0) {
        elements.tgChannelsListContainer.innerHTML = '<p class="muted" style="font-size: 0.82rem;">No Telegram channels connected yet.</p>';
        state.activeTelegramChannel = null;
        saveStateToStorage();
        return;
      }

      elements.tgChannelsListContainer.innerHTML = '';
      data.channels.forEach(ch => {
        const item = document.createElement('div');
        item.className = 'connected-channel-card';
        
        const activeClass = state.activeTelegramChannel === ch.id ? 'active' : '';
        const selectBtn = `<button class="btn-select-active-channel ${activeClass}" data-id="${ch.id}" style="padding: 5px 10px; min-height: 28px; font-size: 0.78rem; font-weight: 600;">Select</button>`;

        item.innerHTML = `
          <div>
            <strong style="font-family: var(--font-logo);">${ch.name}</strong> (${ch.type})<br>
            <span class="muted" style="font-size: 0.78rem;">Chat ID: ${ch.chat_id}</span>
          </div>
          <div>${selectBtn}</div>
        `;
        elements.tgChannelsListContainer.appendChild(item);
      });

      // Bind Select Active triggers
      document.querySelectorAll('.btn-select-active-channel').forEach(btn => {
        btn.addEventListener('click', () => {
          const id = parseInt(btn.getAttribute('data-id'));
          state.activeTelegramChannel = id;
          saveStateToStorage();
          
          alert(`Active channel output changed successfully.`);
          loadTelegramChannels();
        });
      });
    }
  } catch (e) {
    elements.tgChannelsListContainer.innerHTML = `<p class="muted">Error: ${e.message}</p>`;
  }
}

// ==========================================
// CORE HELPERS
// ==========================================

function escapeHtml(text) {
  if (!text) return '';
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#039;");
}

// ==========================================
// INITIALIZER
// ==========================================

window.addEventListener('DOMContentLoaded', () => {
  loadStateFromStorage();
  
  // Set initial settings inputs
  initTabNavigation();
  initFileInputIngest();
  initSettingsPanel();

  // Load defaults on start
  elements.activeThemePill.textContent = state.theme.replace('-', ' ');
  
  // Sync the active button highlights for themes
  elements.themeSelectButtons.forEach(btn => {
    if (btn.getAttribute('data-theme') === state.theme) {
      btn.classList.add('active');
    } else {
      btn.classList.remove('active');
    }
  });

  // Switch to initial tab view
  switchTab(state.activeTab);
});
