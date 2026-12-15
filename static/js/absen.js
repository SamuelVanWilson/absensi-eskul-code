const STORAGE_KEY = 'ekskul_student_data';
const STORAGE_EXPIRATION = 365 * 24 * 60 * 60 * 1000; // 1 year in milliseconds

const loadingState = document.getElementById('loading-state');
const registrationForm = document.getElementById('registration-form');
const successState = document.getElementById('success-state');
const alreadyState = document.getElementById('already-state');
const errorMessage = document.getElementById('error-message');
const registerForm = document.getElementById('register-form');

document.addEventListener('DOMContentLoaded', () => {
    checkExistingStudent();
});

/**
 * Save student data to localStorage with expiration timestamp
 */
function saveStudentData(data) {
    const dataWithExpiry = {
        ...data,
        expiresAt: Date.now() + STORAGE_EXPIRATION
    };
    localStorage.setItem(STORAGE_KEY, JSON.stringify(dataWithExpiry));
}

/**
 * Get student data from localStorage and check if expired
 * Returns null if expired or not found
 */
function getStudentData() {
    const stored = localStorage.getItem(STORAGE_KEY);
    if (!stored) return null;

    try {
        const data = JSON.parse(stored);

        // Check if expired
        if (data.expiresAt && Date.now() > data.expiresAt) {
            localStorage.removeItem(STORAGE_KEY);
            return null;
        }

        return data;
    } catch (error) {
        console.error('Error parsing stored data:', error);
        localStorage.removeItem(STORAGE_KEY);
        return null;
    }
}

function checkExistingStudent() {
    const studentData = getStudentData();
    if (studentData) {
        silentSubmitAttendance(studentData);
    } else {
        showRegistrationForm();
    }
}

async function showRegistrationForm() {
    loadingState.style.display = 'none';
    registrationForm.style.display = 'block';
    await loadClasses();
    registerForm.addEventListener('submit', handleRegistration);
}

async function loadClasses() {
    try {
        const response = await fetch('/api/classes');
        const result = await response.json();
        if (result.success) {
            const kelasSelect = document.getElementById('kelas');
            kelasSelect.innerHTML = '<option value="">Pilih Kelas</option>';
            result.data.forEach(kelas => {
                const option = document.createElement('option');
                option.value = kelas;
                option.textContent = kelas;
                kelasSelect.appendChild(option);
            });
        }
    } catch (error) {
        console.error('Error loading classes:', error);
    }
}

async function handleRegistration(e) {
    e.preventDefault();
    const nama = document.getElementById('nama').value.trim();
    const kelas = document.getElementById('kelas').value;
    const submitBtn = document.getElementById('submit-btn');

    if (!nama || !kelas) {
        showError('Nama dan kelas harus diisi');
        return;
    }

    submitBtn.disabled = true;
    submitBtn.textContent = 'Memproses...';
    hideError();

    try {
        // Register/fetch student data
        const registerResponse = await fetch('/api/register', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ nama, kelas })
        });

        const registerResult = await registerResponse.json();

        if (!registerResult.success) {
            throw new Error(registerResult.message);
        }

        const studentData = registerResult.data;

        // Save to localStorage with expiration
        saveStudentData(studentData);

        // Submit attendance
        const attendanceResponse = await fetch('/api/attendance', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ student_id: studentData.id })
        });

        const attendanceResult = await attendanceResponse.json();

        if (!attendanceResult.success) {
            throw new Error(attendanceResult.message);
        }

        showSuccess(attendanceResult.data);
    } catch (error) {
        showError(error.message || 'Terjadi kesalahan');
        submitBtn.disabled = false;
        submitBtn.textContent = '✓ Daftar & Absen';
    }
}

async function silentSubmitAttendance(studentData) {
    try {
        const response = await fetch('/api/attendance', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify({ student_id: studentData.id })
        });

        const result = await response.json();

        if (result.success) {
            if (result.already_attended) {
                showAlreadyAttended(result.data);
            } else {
                showSuccess(result.data);
            }
        } else {
            if (response.status === 404) {
                // Student not found in database, need to re-register
                localStorage.removeItem(STORAGE_KEY);
                showRegistrationForm();
            } else {
                throw new Error(result.message);
            }
        }
    } catch (error) {
        console.error('Silent submit error:', error);
        showRegistrationForm();
        showError('Gagal melakukan absensi otomatis. Silakan coba lagi.');
    }
}

function showSuccess(data) {
    loadingState.style.display = 'none';
    registrationForm.style.display = 'none';
    successState.style.display = 'block';
    document.getElementById('success-name').textContent = data.nama;
    document.getElementById('success-class').textContent = `Kelas: ${data.kelas}`;
    document.getElementById('success-time').textContent = formatDateTime(data.timestamp);
}

function showAlreadyAttended(data) {
    loadingState.style.display = 'none';
    registrationForm.style.display = 'none';
    alreadyState.style.display = 'block';
    document.getElementById('already-name').textContent = data.nama;
    document.getElementById('already-class').textContent = `Kelas: ${data.kelas}`;
    document.getElementById('already-time').textContent = `Tercatat pada: ${formatDateTime(data.timestamp)}`;
}

function showError(message) {
    errorMessage.textContent = message;
    errorMessage.style.display = 'block';
}

function hideError() {
    errorMessage.style.display = 'none';
}

function formatDateTime(isoString) {
    const date = new Date(isoString);
    return date.toLocaleString('id-ID', {
        weekday: 'long',
        year: 'numeric',
        month: 'long',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit'
    });
}