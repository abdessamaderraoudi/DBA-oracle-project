const API_URL = "http://localhost:8000";

document.addEventListener('DOMContentLoaded', () => {
    checkOracleStatus();
    refreshAll();
});

// Navigation simple
function showSection(sectionId) {
    // 1. CACHER TOUTES LES SECTIONS
    // On sélectionne tous les divs qui commencent par "section-"
    const sections = document.querySelectorAll('[id^="section-"]');
    sections.forEach(function(section) {
        section.style.display = 'none';
    });

    // 2. AFFICHER UNIQUEMENT LA SECTION DEMANDÉE
    const target = document.getElementById('section-' + sectionId);
    if (target) {
        target.style.display = 'block';
    }

    // 3. GESTION DU MENU ACTIF (Optionnel : pour que le bouton reste rouge)
    // On retire la classe 'active' de tous les liens
    const navLinks = document.querySelectorAll('.sidebar nav a');
    navLinks.forEach(link => link.classList.remove('active'));
    
    // On l'ajoute au lien cliqué (basé sur l'événement click)
    // Note: Pour que cela marche parfaitement, il faudrait passer 'this' dans le HTML,
    // mais le code ci-dessus règle déjà votre problème d'affichage.
}

// ---- LOGIQUE DASHBOARD ----
async function checkOracleStatus() {
    try {
        const res = await fetch(`${API_URL}/api/oracle/status`);
        const data = await res.json();
        const el = document.getElementById('status-indicator');
        el.innerText = data.oracle_status === "Connected" ? `En ligne (${data.mode})` : "Déconnecté";
        el.className = data.oracle_status === "Connected" ? "status success" : "status error";
    } catch(e) { console.error(e); }
}

async function refreshAll() {
    // --- AUDIT (On garde ça ici) ---
    try {
        const auditRes = await fetch(`${API_URL}/api/oracle/audit`);
        const auditData = await auditRes.json();
        
        // Sécurité si auditData n'est pas ce qu'on attend
        if (auditData.logs) {
            document.getElementById('audit-count').innerText = auditData.count + ' logs';
            document.getElementById('audit-body').innerHTML = auditData.logs.map(l => 
                `<tr style="color:${l.RETURNCODE!==0?'red':'inherit'}"><td>${l.SESSIONID}</td><td>${l.USERNAME}</td><td>${l.ACTION_NAME}</td><td>${l.RETURNCODE}</td><td>${l.TIMESTAMP}</td></tr>`
            ).join('');
        }
    } catch(e) { console.log("Audit non dispo"); }

    // --- PERFORMANCE ---
    // ON SUPPRIME la gestion de la performance ici.
    // C'est la fonction 'updatePerformance()' tout en bas du fichier 
    // qui s'en occupe maintenant automatiquement toutes les 2 secondes.
}

// ---- LOGIQUE CHATBOT ----
function handleEnter(e) {
    if (e.key === 'Enter') sendMessage();
}

async function sendMessage() {
    const input = document.getElementById('user-input');
    const text = input.value.trim();
    if (!text) return;

    // 1. Affiche message user
    addMessage(text, 'user');
    input.value = '';

    // 2. Loading...
    const loadingId = addMessage('Analyse en cours...', 'bot', true);

    try {
        // 3. Appel API
        const response = await fetch(`${API_URL}/api/ai/chat`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ question: text })
        });
        const data = await response.json();

        // 4. Mise à jour réponse
        document.getElementById(loadingId).remove(); // Retire "Analyse..."
        
        // Affiche la réponse + source RAG si dispo
        let finalHtml = data.response.replace(/\n/g, '<br>');
        if(data.context_used && data.context_used.length > 0) {
            finalHtml += `<div class="context-source">🔍 Basé sur : ${data.context_used[0].substring(0, 50)}...</div>`;
        }
        addMessage(finalHtml, 'bot');

    } catch (e) {
        document.getElementById(loadingId).innerText = "Erreur de connexion avec le cerveau IA.";
    }
}

function addMessage(html, type, isTemp = false) {
    const history = document.getElementById('chat-history');
    const id = 'msg-' + Date.now();
    const div = document.createElement('div');
    div.className = `message ${type}`;
    div.id = id;
    div.innerHTML = `<div class="bubble">${html}</div>`;
    history.appendChild(div);
    history.scrollTop = history.scrollHeight;
    return id;
}

async function runSecurityScan() {
    const risksDiv = document.getElementById('sec-risks');
    const scoreBadge = document.getElementById('sec-score');
    
    risksDiv.innerHTML = '<p class="status pending">Audit en cours...</p>';
    
    try {
        const response = await fetch(`${API_URL}/api/security/scan`, {method: 'POST'});
        const data = await response.json();
        
        // Couleur du score
        let color = 'green';
        if(data.score < 80) color = 'orange';
        if(data.score < 50) color = 'red';
        
        scoreBadge.innerText = `Score de Sécurité : ${data.score}/100`;
        scoreBadge.style.backgroundColor = color;

        // Affichage des risques
        if (data.risks.length === 0) {
            risksDiv.innerHTML = '<p class="status success">Aucune faille détectée.</p>';
        } else {
            risksDiv.innerHTML = data.risks.map(risk => 
                `<div style="padding: 10px; border-left: 4px solid #e74c3c; background: #fadbd8; margin-bottom: 10px;">
                    <i class="fas fa-exclamation-triangle"></i> ${risk}
                </div>`
            ).join('');
        }
        
    } catch (e) {
        risksDiv.innerHTML = "Erreur lors de l'audit.";
    }
}

async function scanAnomalies() {
    const tbody = document.getElementById('anomalies-body');
    tbody.innerHTML = '<tr><td colspan="4">Analyse IA en cours...</td></tr>';
    
    try {
        const response = await fetch(`${API_URL}/api/security/anomalies`, {method: 'POST'});
        const data = await response.json();
        
        // 1. GESTION D'ERREUR BACKEND
        if (data.error) {
            tbody.innerHTML = `<tr><td colspan="4" style="color:red">⚠️ ${data.error}</td></tr>`;
            return;
        }

        // 2. CAS : RIEN TROUVÉ
        if (!data.details || data.details.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4" style="color:green"><i class="fas fa-check-circle"></i> Aucun comportement suspect détecté.</td></tr>';
            return;
        }

        // 3. AFFICHAGE DES ALERTES
        tbody.innerHTML = data.details.map(alert => `
            <tr style="background-color: ${alert.level === 'CRITIQUE' ? '#fadbd8' : '#fef9e7'}">
                <td><span class="badge ${alert.level === 'CRITIQUE' ? 'error' : 'warning'}" style="background:${alert.level === 'CRITIQUE' ? '#c0392b' : '#f39c12'}">${alert.level}</span></td>
                <td><strong>${alert.user}</strong></td>
                <td><code style="color:#c0392b">${alert.query}</code></td>
                <td>${alert.reasons.join(', ')}</td>
            </tr>
        `).join('');
        
    } catch (e) {
        console.error(e);
        tbody.innerHTML = `<tr><td colspan="4" style="color:red">Erreur JS: ${e.message}</td></tr>`;
    }
}


// MODULE 7 : Backup Strategy
async function analyzeBackup() {
    const div = document.getElementById('backup-result');
    div.innerHTML = "Analyse de la volumétrie...";
    
    try {
        const res = await fetch(`${API_URL}/api/backup/analyze`);
        const data = await res.json();
        
        div.innerHTML = `
            <div style="margin-bottom: 10px;">
                <strong>Taille DB :</strong> ${data.current_size}<br>
                <strong>Statut :</strong> <span class="badge" style="background:green">${data.status}</span>
            </div>
            <div style="background:#f8f9fa; padding:10px; border-left: 4px solid #3498db;">
                <strong>Recommandation :</strong><br>
                ${data.strategy}
            </div>
            <br><strong>Commandes suggérées :</strong>
            <pre style="background:#eee; padding:5px;">${data.commands.join('\n')}</pre>
        `;
    } catch(e) { div.innerText = "Erreur analyse."; }
}

// MODULE 8 : Recovery Generator
async function generateRecovery() {
    const scenario = document.getElementById('incident-select').value;
    const resultBox = document.getElementById('recovery-result');
    
    try {
        const res = await fetch(`${API_URL}/api/recovery/generate`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({ scenario: scenario })
        });
        const data = await res.json();
        
        resultBox.style.display = 'block';
        resultBox.innerText = `--- PLAN D'ACTION ---\n` + 
                              data.steps.map((s, i) => `${i+1}. ${s}`).join('\n') + 
                              `\n\n--- SCRIPT RMAN ---\n` + 
                              data.rman_script;
    } catch(e) { alert("Erreur génération"); }
}



async function updatePerformance() {
    try {
        const response = await fetch(`${API_URL}/api/oracle/performance`);
        const data = await response.json();
        
        // On cible le corps du tableau HTML (assurez-vous d'avoir un <tbody id="perf-body"> dans index.html)
        const tbody = document.getElementById('perf-body');
        if (!tbody) return; // Sécurité si l'élément n'existe pas

        if (data.length === 0) {
            tbody.innerHTML = '<tr><td colspan="4">Aucune requête lourde en cours.</td></tr>';
            return;
        }

        // On génère les lignes du tableau
        tbody.innerHTML = data.map(row => `
            <tr>
                <td><strong>${row.USERNAME}</strong></td>
                <td>${row.SID}</td>
                <td><code style="color:#e74c3c">${row.SQL_TEXT.substring(0, 50)}...</code></td>
                <td>${row.CPU_TIME}</td>
            </tr>
        `).join('');
        
    } catch (e) {
        console.error("Erreur perf:", e);
    }
}

// Assurez-vous que cette fonction est appelée régulièrement, par exemple toutes les 2 secondes
setInterval(updatePerformance, 2000);