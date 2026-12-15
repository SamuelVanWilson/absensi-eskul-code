let refreshInterval;
let absenUrl = '';
let deleteTargetId = null;
let deleteTargetName = null;
let serverShutdownTime = null;
let timerInterval = null;

// Pagination state
let currentPage = 1;
let studentsPerPage = 6;
let allStudents = [];
let filteredStudents = [];

document.addEventListener('DOMContentLoaded', () => {
    initIcons();
    initQRCode();
    initDatePicker();
    loadAttendance();
    loadStudentCount();
    loadAllStudents();
    initExportModal();
    initDeleteModal();
    initTimerModal();
    initFullscreen();
    initServerTimer();
    startAutoRefresh();
});

function initIcons() {
    // Inject SVG icons into the page
    document.getElementById('refresh-icon-1').innerHTML = Icons.refresh;
    document.getElementById('refresh-icon-2').innerHTML = Icons.refresh;
    document.getElementById('download-icon').innerHTML = Icons.download;
    document.getElementById('search-icon').innerHTML = Icons.search;
    document.getElementById('settings-icon').innerHTML = Icons.settings;
}

function initQRCode() {
    const qrContainer = document.getElementById('qrcode');
    const qrUrlDisplay = document.getElementById('qr-url');
    const protocol = window.location.protocol;
    const host = window.location.host;
    absenUrl = `${protocol}//${host}/absen`;
    qrUrlDisplay.textContent = absenUrl;
    qrContainer.innerHTML = '';
    if (typeof QRCode !== 'undefined') {
        const qr = new QRCode(qrContainer, {
            text: absenUrl,
            width: 200,
            height: 200,
            colorDark: '#000000',
            colorLight: '#ffffff',
            correctLevel: QRCode.CorrectLevel.H
        });
        setTimeout(() => {
            const canvas = qrContainer.querySelector('canvas');
            const img = qrContainer.querySelector('img');
            if (canvas) {
                canvas.style.display = 'block';
                canvas.style.margin = '0 auto';
                canvas.style.width = '200px';
                canvas.style.height = '200px';
                canvas.style.maxWidth = '200px';
                canvas.style.maxHeight = '200px';
                canvas.width = 200;
                canvas.height = 200;
            }
            if (img) {
                img.style.display = 'block';
                img.style.margin = '0 auto';
                img.style.width = '200px';
                img.style.height = '200px';
                img.style.maxWidth = '200px';
                img.style.maxHeight = '200px';
            }
        }, 100);
    }
}

function initFullscreen() {
    const fullscreenBtn = document.getElementById('fullscreen-btn');
    const fullscreenOverlay = document.getElementById('fullscreen-overlay');
    const fullscreenClose = document.getElementById('fullscreen-close');
    const fullscreenQr = document.getElementById('fullscreen-qr');
    const fullscreenUrl = document.getElementById('fullscreen-url');
    fullscreenBtn.addEventListener('click', () => {
        fullscreenQr.innerHTML = '';
        const size = Math.min(window.innerWidth, window.innerHeight) * 0.6;
        if (typeof QRCode !== 'undefined') {
            const qr = new QRCode(fullscreenQr, {
                text: absenUrl,
                width: size,
                height: size,
                colorDark: '#000000',
                colorLight: '#ffffff',
                correctLevel: QRCode.CorrectLevel.H
            });
            setTimeout(() => {
                const canvas = fullscreenQr.querySelector('canvas');
                const img = fullscreenQr.querySelector('img');
                if (canvas) {
                    canvas.style.display = 'block';
                    canvas.style.margin = '0 auto';
                    canvas.style.width = size + 'px';
                    canvas.style.height = size + 'px';
                    canvas.width = size;
                    canvas.height = size;
                }
                if (img) {
                    img.style.display = 'block';
                    img.style.margin = '0 auto';
                    img.style.width = size + 'px';
                    img.style.height = size + 'px';
                }
            }, 100);
        }
        fullscreenUrl.textContent = absenUrl;
        fullscreenOverlay.classList.add('active');
        if (document.documentElement.requestFullscreen) {
            document.documentElement.requestFullscreen();
        }
    });
    const closeFullscreen = () => {
        fullscreenOverlay.classList.remove('active');
        if (document.exitFullscreen && document.fullscreenElement) {
            document.exitFullscreen();
        }
    };
    fullscreenClose.addEventListener('click', closeFullscreen);
    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            closeFullscreen();
        }
    });
    fullscreenOverlay.addEventListener('click', (e) => {
        if (e.target === fullscreenOverlay) {
            closeFullscreen();
        }
    });
}

function initDatePicker() {
    const datePicker = document.getElementById('date-filter');
    const today = new Date().toISOString().split('T')[0];
    datePicker.value = today;
    datePicker.addEventListener('change', () => {
        loadAttendance(datePicker.value);
    });
}

async function loadAttendance(date = null) {
    const tbody = document.getElementById('attendance-list');
    const totalHadir = document.getElementById('total-hadir');
    try {
        const url = date ? `/api/attendance?date=${date}` : '/api/attendance';
        const response = await fetch(url);
        const result = await response.json();
        if (result.success) {
            const data = result.data;
            totalHadir.textContent = result.total;
            if (data.length === 0) {
                tbody.innerHTML = `
                    <tr>
                        <td colspan="4" class="empty-state">
                            <div style="padding: 2rem;">${Icons.inbox}</div>
                            <p>Belum ada yang absen</p>
                        </td>
                    </tr>
                `;
            } else {
                tbody.innerHTML = data.map((item, index) => `
                    <tr>
                        <td>${index + 1}</td>
                        <td><strong>${escapeHtml(item.nama)}</strong></td>
                        <td><span class="badge">${escapeHtml(item.kelas)}</span></td>
                        <td>${formatTime(item.timestamp)}</td>
                    </tr>
                `).join('');
            }
        }
    } catch (error) {
        console.error('Error loading attendance:', error);
        tbody.innerHTML = `
            <tr>
                <td colspan="4" class="empty-state">
                    <p style="color: var(--error-color);">${Icons.xCircle} Gagal memuat data</p>
                </td>
            </tr>
        `;
    }
}

async function loadStudentCount() {
    const totalSiswa = document.getElementById('total-siswa');
    try {
        const response = await fetch('/api/students');
        const result = await response.json();
        if (result.success) {
            totalSiswa.textContent = result.total;
        }
    } catch (error) {
        console.error('Error loading students:', error);
    }
}

async function loadAllStudents() {
    const tbody = document.getElementById('students-list');
    try {
        const response = await fetch('/api/students');
        const result = await response.json();
        if (result.success) {
            allStudents = result.data;
            filteredStudents = [...allStudents];
            currentPage = 1;
            renderStudentsTable();
        }
    } catch (error) {
        console.error('Error loading students:', error);
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-state">
                    <p style="color: var(--error-color);">${Icons.xCircle} Gagal memuat data siswa</p>
                </td>
            </tr>
        `;
    }
}

function renderStudentsTable() {
    const tbody = document.getElementById('students-list');
    const totalStudents = filteredStudents.length;

    if (totalStudents === 0) {
        tbody.innerHTML = `
            <tr>
                <td colspan="5" class="empty-state">
                    <div style="padding: 1.5rem;">${Icons.users}</div>
                    <p>Tidak ada siswa ditemukan</p>
                </td>
            </tr>
        `;
        document.getElementById('pagination-info').textContent = 'Menampilkan 0-0 dari 0 siswa';
        document.getElementById('students-pagination').innerHTML = '<span class="pagination-info">Menampilkan 0-0 dari 0 siswa</span>';
        return;
    }

    const startIndex = (currentPage - 1) * studentsPerPage;
    const endIndex = Math.min(startIndex + studentsPerPage, totalStudents);
    const studentsToShow = filteredStudents.slice(startIndex, endIndex);

    tbody.innerHTML = studentsToShow.map((student, index) => `
        <tr>
            <td>${startIndex + index + 1}</td>
            <td><strong>${escapeHtml(student.name)}</strong></td>
            <td><span class="badge">${escapeHtml(student.kelas || '-')}</span></td>
            <td>${formatDate(student.created_at)}</td>
            <td>
                <button class="btn btn-sm" style="background: var(--error-color); color: white; padding: 0.4rem 0.8rem; font-size: 0.85rem;" onclick="confirmDeleteStudent('${student.id}', '${escapeHtml(student.name)}')">
                    ${Icons.trash} Hapus
                </button>
            </td>
        </tr>
    `).join('');

    renderPagination(totalStudents, startIndex, endIndex);
}

function renderPagination(total, start, end) {
    const totalPages = Math.ceil(total / studentsPerPage);
    const paginationContainer = document.getElementById('students-pagination');

    let paginationHTML = `<span class="pagination-info" id="pagination-info">Menampilkan ${start + 1}-${end} dari ${total} siswa</span>`;

    if (totalPages > 1) {
        paginationHTML += `
            <button class="pagination-btn" ${currentPage === 1 ? 'disabled' : ''} onclick="changePage(${currentPage - 1})">
                ${Icons.chevronLeft}
            </button>
        `;

        // Show page numbers
        const maxPagesToShow = 5;
        let startPage = Math.max(1, currentPage - Math.floor(maxPagesToShow / 2));
        let endPage = Math.min(totalPages, startPage + maxPagesToShow - 1);

        if (endPage - startPage < maxPagesToShow - 1) {
            startPage = Math.max(1, endPage - maxPagesToShow + 1);
        }

        if (startPage > 1) {
            paginationHTML += `<button class="pagination-btn" onclick="changePage(1)">1</button>`;
            if (startPage > 2) {
                paginationHTML += `<span style="padding: 0 0.5rem; color: var(--text-muted);">...</span>`;
            }
        }

        for (let i = startPage; i <= endPage; i++) {
            paginationHTML += `
                <button class="pagination-btn ${i === currentPage ? 'active' : ''}" onclick="changePage(${i})">
                    ${i}
                </button>
            `;
        }

        if (endPage < totalPages) {
            if (endPage < totalPages - 1) {
                paginationHTML += `<span style="padding: 0 0.5rem; color: var(--text-muted);">...</span>`;
            }
            paginationHTML += `<button class="pagination-btn" onclick="changePage(${totalPages})">${totalPages}</button>`;
        }

        paginationHTML += `
            <button class="pagination-btn" ${currentPage === totalPages ? 'disabled' : ''} onclick="changePage(${currentPage + 1})">
                ${Icons.chevronRight}
            </button>
        `;
    }

    paginationContainer.innerHTML = paginationHTML;
}

function changePage(page) {
    currentPage = page;
    renderStudentsTable();
}

function searchStudents(query) {
    const searchTerm = query.toLowerCase().trim();
    if (searchTerm === '') {
        filteredStudents = [...allStudents];
    } else {
        filteredStudents = allStudents.filter(student =>
            student.name.toLowerCase().includes(searchTerm) ||
            (student.kelas && student.kelas.toLowerCase().includes(searchTerm))
        );
    }
    currentPage = 1;
    renderStudentsTable();
}

function confirmDeleteStudent(studentId, studentName) {
    deleteTargetId = studentId;
    deleteTargetName = studentName;
    document.getElementById('delete-student-name').textContent = studentName;
    document.getElementById('delete-modal').classList.add('active');
}

async function deleteStudent() {
    if (!deleteTargetId) return;
    try {
        const response = await fetch(`/api/students/${deleteTargetId}`, {
            method: 'DELETE'
        });
        const result = await response.json();
        if (result.success) {
            alert(`✅ ${result.message}`);
            document.getElementById('delete-modal').classList.remove('active');
            loadAllStudents();
            loadStudentCount();
            loadAttendance(document.getElementById('date-filter').value);
        } else {
            alert(`❌ ${result.message}`);
        }
    } catch (error) {
        console.error('Error deleting student:', error);
        alert('❌ Gagal menghapus siswa. Silakan coba lagi.');
    } finally {
        deleteTargetId = null;
        deleteTargetName = null;
    }
}

function initDeleteModal() {
    const modal = document.getElementById('delete-modal');
    const closeBtn = document.getElementById('delete-modal-close');
    const cancelBtn = document.getElementById('delete-cancel');
    const confirmBtn = document.getElementById('delete-confirm');
    const closeModal = () => {
        modal.classList.remove('active');
        deleteTargetId = null;
        deleteTargetName = null;
    };
    closeBtn.addEventListener('click', closeModal);
    cancelBtn.addEventListener('click', closeModal);
    confirmBtn.addEventListener('click', deleteStudent);
    modal.addEventListener('click', (e) => {
        if (e.target === modal) closeModal();
    });

    const refreshStudentsBtn = document.getElementById('refresh-students-btn');
    refreshStudentsBtn.addEventListener('click', () => {
        refreshStudentsBtn.style.transform = 'rotate(360deg)';
        setTimeout(() => refreshStudentsBtn.style.transform = '', 500);
        loadAllStudents();
    });

    // Search functionality
    const searchInput = document.getElementById('student-search');
    searchInput.addEventListener('input', (e) => {
        searchStudents(e.target.value);
    });
}

function initServerTimer() {
    // Check if timer is already set
    const savedTimeout = localStorage.getItem('server_timeout');

    if (!savedTimeout) {
        // Show timer modal on first load
        setTimeout(() => {
            document.getElementById('timer-modal').classList.add('active');
        }, 500);
    } else {
        startServerCountdown(parseInt(savedTimeout));
    }
}

function initTimerModal() {
    const modal = document.getElementById('timer-modal');
    const closeBtn = document.getElementById('timer-modal-close');
    const cancelBtn = document.getElementById('timer-cancel');
    const saveBtn = document.getElementById('timer-save');
    const customInput = document.getElementById('custom-timer-input');
    const presetButtons = document.querySelectorAll('.timer-preset');
    const settingsBtn = document.getElementById('timer-settings-btn');

    let selectedMinutes = null;

    presetButtons.forEach(btn => {
        btn.addEventListener('click', () => {
            selectedMinutes = parseInt(btn.dataset.minutes);
            customInput.value = '';
            presetButtons.forEach(b => b.classList.remove('active'));
            btn.classList.add('active');
        });
    });

    customInput.addEventListener('input', () => {
        selectedMinutes = parseInt(customInput.value) || null;
        presetButtons.forEach(b => b.classList.remove('active'));
    });

    const closeModal = () => {
        modal.classList.remove('active');
    };

    closeBtn.addEventListener('click', closeModal);
    cancelBtn.addEventListener('click', closeModal);

    saveBtn.addEventListener('click', () => {
        const minutes = selectedMinutes || parseInt(customInput.value);

        if (!minutes || minutes < 10 || minutes > 1440) {
            alert('⚠️ Masukkan durasi antara 10-1440 menit');
            return;
        }

        localStorage.setItem('server_timeout', minutes.toString());
        startServerCountdown(minutes);
        closeModal();
    });

    settingsBtn.addEventListener('click', () => {
        modal.classList.add('active');
    });

    modal.addEventListener('click', (e) => {
        if (e.target === modal) closeModal();
    });
}

function startServerCountdown(minutes) {
    if (timerInterval) {
        clearInterval(timerInterval);
    }

    serverShutdownTime = Date.now() + (minutes * 60 * 1000);
    updateTimerDisplay();

    timerInterval = setInterval(() => {
        updateTimerDisplay();
    }, 1000);
}

function updateTimerDisplay() {
    const now = Date.now();
    const remaining = serverShutdownTime - now;

    if (remaining <= 0) {
        clearInterval(timerInterval);
        document.getElementById('timer-display').textContent = '00:00:00';
        document.getElementById('server-timer').classList.add('warning');
        alert('⏰ Waktu server habis! Server akan dimatikan.');
        // In a real scenario, you would call an API to shutdown the server
        // For now, we just show a message
        return;
    }

    const hours = Math.floor(remaining / (1000 * 60 * 60));
    const minutes = Math.floor((remaining % (1000 * 60 * 60)) / (1000 * 60));
    const seconds = Math.floor((remaining % (1000 * 60)) / 1000);

    const timeString = `${String(hours).padStart(2, '0')}:${String(minutes).padStart(2, '0')}:${String(seconds).padStart(2, '0')}`;
    document.getElementById('timer-display').textContent = timeString;

    // Add warning class if less than 10 minutes remaining
    const timerElement = document.getElementById('server-timer');
    if (remaining < 10 * 60 * 1000) {
        timerElement.classList.add('warning');
    } else {
        timerElement.classList.remove('warning');
    }
}

function startAutoRefresh() {
    const refreshBtn = document.getElementById('refresh-btn');
    refreshInterval = setInterval(() => {
        const date = document.getElementById('date-filter').value;
        loadAttendance(date);
        loadStudentCount();
    }, 5000);
    refreshBtn.addEventListener('click', () => {
        refreshBtn.style.transform = 'rotate(360deg)';
        setTimeout(() => refreshBtn.style.transform = '', 500);
        const date = document.getElementById('date-filter').value;
        loadAttendance(date);
        loadStudentCount();
    });
}

function initExportModal() {
    const modal = document.getElementById('export-modal');
    const exportBtn = document.getElementById('export-btn');
    const closeBtn = document.getElementById('modal-close');
    const cancelBtn = document.getElementById('modal-cancel');
    const confirmBtn = document.getElementById('modal-export');
    const startDate = document.getElementById('export-start-date');
    const endDate = document.getElementById('export-end-date');
    const today = new Date().toISOString().split('T')[0];
    startDate.value = today;
    endDate.value = today;
    exportBtn.addEventListener('click', () => {
        modal.classList.add('active');
    });
    const closeModal = () => modal.classList.remove('active');
    closeBtn.addEventListener('click', closeModal);
    cancelBtn.addEventListener('click', closeModal);
    modal.addEventListener('click', (e) => {
        if (e.target === modal) closeModal();
    });
    confirmBtn.addEventListener('click', () => {
        const start = startDate.value;
        const end = endDate.value;
        if (!start || !end) {
            alert('Pilih rentang tanggal terlebih dahulu');
            return;
        }
        const exportUrl = `/api/export?start_date=${start}&end_date=${end}`;
        window.location.href = exportUrl;
        closeModal();
    });
}

function formatTime(isoString) {
    const date = new Date(isoString);
    return date.toLocaleTimeString('id-ID', {
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit'
    });
}

function formatDate(isoString) {
    if (!isoString) return '-';
    const date = new Date(isoString);
    return date.toLocaleDateString('id-ID', {
        day: '2-digit',
        month: '2-digit',
        year: 'numeric'
    });
}

function escapeHtml(text) {
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}