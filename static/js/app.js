// Variables globales
let uploadedImageFile = null;
let uploadedVideoFile = null;
let videoFilename = null;
let currentJobId = null;

// Eventos de carga de archivos
document.getElementById('imageInput').addEventListener('change', handleImageSelect);
document.getElementById('videoInput').addEventListener('change', handleVideoSelect);

function handleImageSelect(event) {
    const file = event.target.files[0];
    if (file) {
        uploadedImageFile = file;
        const reader = new FileReader();
        reader.onload = function(e) {
            document.getElementById('imagePreviewImg').src = e.target.result;
            document.querySelector('#imageUploadArea .upload-placeholder').style.display = 'none';
            document.getElementById('imagePreview').style.display = 'block';
        };
        reader.readAsDataURL(file);

        // Limpiar resultados previos cuando se selecciona nueva imagen
        clearResults();
        clearStatus('imageStatus');
    }
}

function handleVideoSelect(event) {
    const file = event.target.files[0];
    if (file) {
        uploadedVideoFile = file;
        const reader = new FileReader();
        reader.onload = function(e) {
            const videoPlayer = document.getElementById('videoPreviewPlayer');
            videoPlayer.src = e.target.result;
            document.querySelector('#videoUploadArea .upload-placeholder').style.display = 'none';
            document.getElementById('videoPreview').style.display = 'block';
        };
        reader.readAsDataURL(file);

        // Limpiar resultados previos cuando se selecciona nuevo video
        clearResults();
        clearStatus('videoStatus');
        clearStatus('analyzeStatus');
        videoFilename = null;
        currentJobId = null;
        document.getElementById('progressContainer').style.display = 'none';
        document.getElementById('progressFill').style.width = '0%';
        updateAnalyzeButton();
    }
}

function removeImage() {
    uploadedImageFile = null;
    document.getElementById('imageInput').value = '';
    document.querySelector('#imageUploadArea .upload-placeholder').style.display = 'block';
    document.getElementById('imagePreview').style.display = 'none';
    clearStatus('imageStatus');
    clearResults();
}

function removeVideo() {
    uploadedVideoFile = null;
    videoFilename = null;
    currentJobId = null;
    document.getElementById('videoInput').value = '';
    document.querySelector('#videoUploadArea .upload-placeholder').style.display = 'block';
    document.getElementById('videoPreview').style.display = 'none';
    clearStatus('videoStatus');
    clearStatus('analyzeStatus');
    document.getElementById('progressContainer').style.display = 'none';
    document.getElementById('progressFill').style.width = '0%';
    updateAnalyzeButton();
    clearResults();
}

function updateThresholdValue(value) {
    document.getElementById('thresholdValue').textContent = value + '%';
}

function showStatus(elementId, message, type) {
    const statusEl = document.getElementById(elementId);
    statusEl.textContent = message;
    statusEl.className = `status ${type}`;
}

function clearStatus(elementId) {
    const statusEl = document.getElementById(elementId);
    statusEl.textContent = '';
    statusEl.className = 'status';
}

function clearResults() {
    const resultsCard = document.getElementById('resultsCard');
    const resultsContent = document.getElementById('resultsContent');
    resultsCard.style.display = 'none';
    resultsContent.innerHTML = '';
}

function setButtonLoading(button, loading) {
    const btnText = button.querySelector('.btn-text');
    const loader = button.querySelector('.loader');

    if (loading) {
        button.disabled = true;
        btnText.style.display = 'none';
        loader.style.display = 'block';
    } else {
        button.disabled = false;
        btnText.style.display = 'block';
        loader.style.display = 'none';
    }
}

async function uploadImage() {
    if (!uploadedImageFile) {
        showStatus('imageStatus', 'Por favor selecciona una imagen primero', 'error');
        return;
    }

    const button = document.activeElement.closest('.btn');
    setButtonLoading(button, true);
    clearStatus('imageStatus');

    const formData = new FormData();
    formData.append('image', uploadedImageFile);

    try {
        const response = await fetch('/api/upload-image', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            showStatus('imageStatus',
                `✓ Persona "${data.person_name}" indexada correctamente`,
                'success'
            );
            // Actualizar estadísticas
            loadStats();
        } else {
            showStatus('imageStatus', `Error: ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus('imageStatus', `Error: ${error.message}`, 'error');
    } finally {
        setButtonLoading(button, false);
    }
}

async function uploadVideo() {
    if (!uploadedVideoFile) {
        showStatus('videoStatus', 'Por favor selecciona un video primero', 'error');
        return;
    }

    const button = document.activeElement.closest('.btn');
    setButtonLoading(button, true);
    clearStatus('videoStatus');

    const formData = new FormData();
    formData.append('video', uploadedVideoFile);

    try {
        showStatus('videoStatus', 'Subiendo video... Esto puede tomar unos minutos', 'info');

        const response = await fetch('/api/upload-video', {
            method: 'POST',
            body: formData
        });

        const data = await response.json();

        if (data.success) {
            videoFilename = data.filename;
            showStatus('videoStatus', `✓ Video "${data.filename}" subido correctamente`, 'success');
            updateAnalyzeButton();
            // Actualizar estadísticas
            loadStats();
        } else {
            showStatus('videoStatus', `Error: ${data.error}`, 'error');
        }
    } catch (error) {
        showStatus('videoStatus', `Error: ${error.message}`, 'error');
    } finally {
        setButtonLoading(button, false);
    }
}

function updateAnalyzeButton() {
    const analyzeBtn = document.getElementById('analyzeBtn');
    if (videoFilename) {
        analyzeBtn.disabled = false;
    } else {
        analyzeBtn.disabled = true;
    }
}

async function analyzeVideo() {
    if (!videoFilename) {
        showStatus('analyzeStatus', 'Por favor sube un video primero', 'error');
        return;
    }

    const button = document.getElementById('analyzeBtn');
    setButtonLoading(button, true);
    clearStatus('analyzeStatus');

    const threshold = document.getElementById('threshold').value;

    try {
        showStatus('analyzeStatus', 'Iniciando análisis...', 'info');

        const response = await fetch('/api/analyze', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                video_filename: videoFilename,
                threshold: parseInt(threshold)
            })
        });

        const data = await response.json();

        if (data.success) {
            currentJobId = data.job_id;
            showStatus('analyzeStatus',
                '✓ Análisis iniciado. Procesando video...',
                'success'
            );

            // Mostrar barra de progreso
            document.getElementById('progressContainer').style.display = 'block';

            // Iniciar polling del estado
            checkAnalysisStatus();
        } else {
            showStatus('analyzeStatus', `Error: ${data.error}`, 'error');
            setButtonLoading(button, false);
        }
    } catch (error) {
        showStatus('analyzeStatus', `Error: ${error.message}`, 'error');
        setButtonLoading(button, false);
    }
}

async function checkAnalysisStatus() {
    if (!currentJobId) return;

    try {
        const response = await fetch(`/api/status/${currentJobId}`);
        const data = await response.json();

        if (data.status === 'COMPLETED') {
            // Análisis completado
            document.getElementById('progressFill').style.width = '100%';
            document.getElementById('progressText').textContent = '✓ Análisis completado';

            setTimeout(() => {
                displayResults(data.results);
                document.getElementById('progressContainer').style.display = 'none';
                const button = document.getElementById('analyzeBtn');
                setButtonLoading(button, false);
                showStatus('analyzeStatus', '✓ Análisis completado con éxito', 'success');
                // Actualizar estadísticas (se incrementó el contador de procesamientos)
                loadStats();
            }, 1000);

        } else if (data.status === 'PROCESSING') {
            // Aún procesando, continuar polling
            animateProgress();
            setTimeout(checkAnalysisStatus, 5000); // Check cada 5 segundos
        } else {
            // Error
            showStatus('analyzeStatus', `Error en el análisis: ${data.error}`, 'error');
            document.getElementById('progressContainer').style.display = 'none';
            const button = document.getElementById('analyzeBtn');
            setButtonLoading(button, false);
        }
    } catch (error) {
        showStatus('analyzeStatus', `Error: ${error.message}`, 'error');
        document.getElementById('progressContainer').style.display = 'none';
        const button = document.getElementById('analyzeBtn');
        setButtonLoading(button, false);
    }
}

function animateProgress() {
    const progressFill = document.getElementById('progressFill');
    const currentWidth = parseInt(progressFill.style.width) || 0;

    // Incremento aleatorio para dar sensación de progreso
    const increment = Math.random() * 10;
    const newWidth = Math.min(currentWidth + increment, 90); // Máximo 90% hasta completar

    progressFill.style.width = newWidth + '%';
}

function displayResults(results) {
    const resultsCard = document.getElementById('resultsCard');
    const resultsContent = document.getElementById('resultsContent');

    if (!results || Object.keys(results).length === 0) {
        resultsContent.innerHTML = `
            <div class="no-results">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor">
                    <circle cx="12" cy="12" r="10"></circle>
                    <line x1="15" y1="9" x2="9" y2="15"></line>
                    <line x1="9" y1="9" x2="15" y2="15"></line>
                </svg>
                <h3>No se encontraron personas</h3>
                <p>No se detectaron personas indexadas en el video</p>
            </div>
        `;
        resultsCard.style.display = 'block';
        return;
    }

    let html = '';

    for (const [personName, segments] of Object.entries(results)) {
        html += `
            <div class="person-result">
                <h3>👤 ${personName.toUpperCase()}</h3>
                <p style="color: #666; margin-bottom: 15px;">
                    Detectado en ${segments.length} segmento${segments.length > 1 ? 's' : ''}
                </p>
                <ul class="timestamp-list">
        `;

        segments.forEach((segment) => {
            const timeRange = segment.inicio === segment.fin
                ? segment.inicio
                : `${segment.inicio} - ${segment.fin}`;

            html += `
                <li class="timestamp-item">
                    <div class="time">⏱️ ${timeRange}</div>
                    <div class="details">
                        Similitud: ${segment.similitud_max}% |
                        Apariciones: ${segment.apariciones} frame${segment.apariciones > 1 ? 's' : ''}
                    </div>
                </li>
            `;
        });

        html += `
                </ul>
            </div>
        `;
    }

    resultsContent.innerHTML = html;
    resultsCard.style.display = 'block';

    // Scroll suave a los resultados
    resultsCard.scrollIntoView({ behavior: 'smooth', block: 'start' });
}

async function loadStats() {
    try {
        const response = await fetch('/api/stats');
        const data = await response.json();

        if (data.success) {
            const stats = data.stats;

            // Actualizar imágenes
            document.getElementById('statImages').textContent = stats.images.total_mb + ' MB';
            document.getElementById('statImagesCount').textContent = stats.images.count + ' archivo' + (stats.images.count !== 1 ? 's' : '');

            // Actualizar videos
            document.getElementById('statVideos').textContent = stats.videos.total_mb + ' MB';
            document.getElementById('statVideosCount').textContent = stats.videos.count + ' archivo' + (stats.videos.count !== 1 ? 's' : '');

            // Actualizar procesamientos
            document.getElementById('statProcessings').textContent = stats.processings.count;
        }
    } catch (error) {
        console.error('Error al cargar estadísticas:', error);
    }
}

// Inicialización
window.addEventListener('load', () => {
    console.log('App cargada correctamente');
    loadStats();
});
