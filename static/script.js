document.addEventListener('DOMContentLoaded', () => {

    // ============================================
    // UI TAB SWITCHING LOGIC
    // ============================================
    const navItems = document.querySelectorAll('.nav-item');
    const viewSections = document.querySelectorAll('.view-section');

    navItems.forEach(item => {
        item.addEventListener('click', (e) => {
            e.preventDefault();
            navItems.forEach(nav => nav.classList.remove('active'));
            item.classList.add('active'); // Keep this line to activate the clicked nav item
            // Hide all sections
            viewSections.forEach(section => section.classList.remove('active'));

            // Show target section
            const targetId = item.getAttribute('data-target');
            document.getElementById(targetId).classList.add('active');
        });
    });

    // ============================================
    // LOGGING UTILITY
    // ============================================
    const logArea = document.getElementById('logArea');
    function addLog(msg, type = "robot-msg") {
        if (!logArea) return;
        const entry = document.createElement('div');
        entry.className = `log-entry ${type}`;

        let prefix = "[info]";
        if (type === "sys-msg") prefix = "[sys]";
        if (type === "sys-ok") prefix = "[ok]";
        if (type === "sys-err") prefix = "[err]";
        if (type === "robot-msg") prefix = "[robot]";

        entry.textContent = `${prefix} ${msg}`;
        logArea.appendChild(entry);
        logArea.scrollTop = logArea.scrollHeight;
    }

    // ============================================
    // CANVAS SIMULATION STATE
    // ============================================
    const canvas = document.getElementById('simCanvas');
    if (!canvas) return; // Exit if not on a page with canvas
    const ctx = canvas.getContext('2d');

    const STATE = {
        robot: { x: 350, y: 350, size: 30, color: '#00e5ff' },
        obstacles: [
            { x: 350, y: 200, w: 60, h: 60 },
            { x: 450, y: 250, w: 60, h: 60 },
            { x: 250, y: 500, w: 60, h: 60 }
        ],
        direction: "STOP", // UP, DOWN, LEFT, RIGHT, STOP
        speedStr: "NORMAL",
        speedMap: { "SLOW": 2, "NORMAL": 4, "FAST": 6 },
        active: true
    };

    function checkCollision(newX, newY) {
        // Boundary collision
        if (newX < 0 || newX + STATE.robot.size > canvas.width ||
            newY < 0 || newY + STATE.robot.size > canvas.height) {
            return true;
        }
        // Obstacle collision
        for (let obs of STATE.obstacles) {
            if (newX < obs.x + obs.w &&
                newX + STATE.robot.size > obs.x &&
                newY < obs.y + obs.h &&
                newY + STATE.robot.size > obs.y) {
                return true;
            }
        }
        return false;
    }

    function updateSimulation() {
        if (!STATE.active) return;

        let speed = STATE.speedMap[STATE.speedStr] || 4;
        let nx = STATE.robot.x;
        let ny = STATE.robot.y;

        if (STATE.direction === "FORWARD" || STATE.direction === "UP") ny -= speed;
        if (STATE.direction === "BACKWARD" || STATE.direction === "DOWN") ny += speed;
        if (STATE.direction === "LEFT") nx -= speed;
        if (STATE.direction === "RIGHT") nx += speed;

        if (STATE.direction !== "STOP") {
            if (!checkCollision(nx, ny)) {
                STATE.robot.x = nx;
                STATE.robot.y = ny;
            } else {
                if (Math.random() < 0.05) addLog(`Collision Avoided. Resetting vector.`, 'sys-err');
            }
        }
    }

    function drawGrid() {
        ctx.strokeStyle = "rgba(0, 229, 255, 0.1)";
        ctx.lineWidth = 1;
        for (let i = 0; i <= canvas.width; i += 50) {
            ctx.beginPath(); ctx.moveTo(i, 0); ctx.lineTo(i, canvas.height); ctx.stroke();
            ctx.beginPath(); ctx.moveTo(0, i); ctx.lineTo(canvas.width, i); ctx.stroke();
        }
    }

    function drawSimulation() {
        ctx.clearRect(0, 0, canvas.width, canvas.height);
        drawGrid();

        // Draw Obstacles
        ctx.fillStyle = "rgba(255, 0, 85, 0.8)";
        STATE.obstacles.forEach(obs => {
            ctx.fillRect(obs.x, obs.y, obs.w, obs.h);
            ctx.strokeStyle = "#ff0055";
            ctx.strokeRect(obs.x, obs.y, obs.w, obs.h);
        });

        // Draw Robot
        ctx.fillStyle = STATE.robot.color;
        ctx.shadowBlur = 15;
        ctx.shadowColor = STATE.robot.color;
        ctx.fillRect(STATE.robot.x, STATE.robot.y, STATE.robot.size, STATE.robot.size);
        ctx.shadowBlur = 0; // reset
    }

    function loop() {
        updateSimulation();
        drawSimulation();
        requestAnimationFrame(loop);
    }
    loop(); // start loop

    // ============================================
    // D-PAD & SPEED CONTROLS
    // ============================================
    document.querySelectorAll('.dpad-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            const dir = btn.getAttribute('data-dir');
            STATE.direction = dir;
            addLog(`Manual Override: ${dir} @ ${STATE.speedStr}`, 'sys-msg');
        });
    });

    document.querySelectorAll('.speed-btn').forEach(btn => {
        btn.addEventListener('click', () => {
            document.querySelectorAll('.speed-btn').forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
            STATE.speedStr = btn.getAttribute('data-speed');
            addLog(`Speed Set: ${STATE.speedStr}`, 'sys-msg');
        });
    });

    // ============================================
    // SPEECH RECOGNITION (WEB API)
    // ============================================
    const voiceBtn = document.getElementById('voiceBtn');
    const voiceStatus = document.getElementById('voiceStatus');

    // Check if browser supports speech recognition
    const windowSpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
    let recognition = null;

    if (windowSpeechRec) {
        recognition = new windowSpeechRec();
        recognition.continuous = false;
        recognition.interimResults = false;
        recognition.lang = 'en-US';

        recognition.onstart = () => {
            voiceStatus.textContent = "Listening...";
            voiceBtn.classList.add('active');
            addLog("Microphone activated. Awaiting command...", "sys-msg");
        };

        recognition.onresult = async (event) => {
            const text = event.results[0][0].transcript;
            voiceStatus.textContent = `Heard: "${text}"`;
            addLog(`Captured Audio: "${text}"`, "sys-msg");

            // Send to Flask Backend for ML Prediction
            try {
                addLog("Sending to Intent Model...", "sys-msg");
                const response = await fetch('/api/command', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ command: text, speed: STATE.speedStr })
                });

                const data = await response.json();
                if (data.direction) {
                    STATE.direction = data.direction;
                    STATE.speedStr = data.speed;
                    addLog(`Inferred Direction: ${data.direction}`, "sys-ok");
                    addLog(`Inferred Speed: ${data.speed}`, "sys-ok");
                }
            } catch (err) {
                addLog("API Error: Backend offline or unreachable.", "sys-err");
            }
        };

        recognition.onerror = (event) => {
            voiceStatus.textContent = "Error listening.";
            addLog(`Speech Recognition Error: ${event.error}`, "sys-err");
            voiceBtn.classList.remove('active');
        };

        recognition.onend = () => {
            voiceBtn.classList.remove('active');
            if (voiceStatus.textContent === "Listening...") voiceStatus.textContent = "Ready for commands...";
        };

        voiceBtn.addEventListener('click', () => {
            recognition.start();
        });
    } else {
        voiceBtn.disabled = true;
        voiceStatus.textContent = "Speech API not supported in this browser.";
        addLog("Speech API not available.", "sys-err");
    }
});
