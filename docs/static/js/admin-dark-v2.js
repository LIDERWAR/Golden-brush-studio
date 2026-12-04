/* ==============================================================================
   GB STUDIO — Force Dark Architecture Theme & Admin Helpers (v2)
   ============================================================================== */
(function() {
    try {
        localStorage.setItem('jazzmin-theme-mode', 'dark');
        document.documentElement.setAttribute('data-bs-theme', 'dark');
    } catch (e) {
        // Storage access may be restricted in private browsing
    }
})();

document.addEventListener('DOMContentLoaded', function() {
    initPriceHelpers();
    initBulkPhotoPreview();
    initBulkVideoPreview();
    initInlineDeleteEnhancer();
});

function initInlineDeleteEnhancer() {
    const deleteCells = document.querySelectorAll('.inline-group td.delete');
    deleteCells.forEach(cell => {
        const checkbox = cell.querySelector('input[type="checkbox"]');
        if (!checkbox || cell.querySelector('.inline-delete-label')) return;

        const label = document.createElement('label');
        label.className = 'inline-delete-label';
        label.setAttribute('for', checkbox.id);
        label.textContent = 'Удалить';
        cell.appendChild(label);

        const row = cell.closest('tr');
        const syncRowState = () => {
            if (row) row.classList.toggle('inline-row-marked-delete', checkbox.checked);
            label.classList.toggle('checked', checkbox.checked);
        };
        checkbox.addEventListener('change', syncRowState);
        syncRowState();
    });
}

function initBulkVideoPreview() {
    const videoInput = document.getElementById('id_extra_videos');
    if (!videoInput) return;

    const previewBox = document.createElement('div');
    previewBox.className = 'bulk-upload-preview';
    videoInput.parentNode.appendChild(previewBox);

    videoInput.addEventListener('change', function() {
        previewBox.innerHTML = '';
        const files = Array.from(videoInput.files || []);
        if (!files.length) return;

        const status = document.createElement('div');
        status.className = 'bulk-upload-status';
        status.textContent = `Выбрано видеороликов: ${files.length} — нажмите «Сохранить» для загрузки в блок мастерской.`;
        previewBox.appendChild(status);

        files.forEach(file => {
            const sizeMb = (file.size / (1024 * 1024)).toFixed(1);
            const chip = document.createElement('div');
            chip.style.cssText = 'padding: 6px 10px; border-radius: 5px; font-size: 0.78rem; background: rgba(255,255,255,0.06); border: 1px solid ' + (file.size > 50 * 1024 * 1024 ? '#ef4444' : '#c5a059') + '; color: #e4e7eb;';
            chip.textContent = `${file.name} (${sizeMb} МБ)` + (file.size > 50 * 1024 * 1024 ? ' — превышает 50 МБ!' : '');
            previewBox.appendChild(chip);
        });
    });
}

function initBulkPhotoPreview() {
    const bulkInput = document.getElementById('id_extra_photos');
    if (!bulkInput) return;

    const previewBox = document.createElement('div');
    previewBox.className = 'bulk-upload-preview';
    bulkInput.parentNode.appendChild(previewBox);

    bulkInput.addEventListener('change', function() {
        previewBox.innerHTML = '';
        const files = Array.from(bulkInput.files || []);
        if (!files.length) return;

        const status = document.createElement('div');
        status.className = 'bulk-upload-status';
        status.textContent = `Выбрано фотографий: ${files.length} — нажмите «Сохранить» для загрузки в галерею.`;
        previewBox.appendChild(status);

        files.forEach(file => {
            if (!file.type.startsWith('image/')) return;
            const img = document.createElement('img');
            img.className = 'bulk-upload-thumb';
            img.alt = file.name;
            img.title = file.name;
            const reader = new FileReader();
            reader.onload = (ev) => {
                img.src = ev.target.result;
            };
            reader.readAsDataURL(file);
            previewBox.appendChild(img);
        });
    });
}

function initPriceHelpers() {
    const priceInput = document.getElementById('id_price');
    if (!priceInput) return;

    // Helper functions for Russian Ruble formatting
    function formatPriceVal(val) {
        if (!val) return 'По запросу';
        val = val.trim();
        if (!val || /запрос/i.test(val)) return 'По запросу';
        const digits = val.replace(/\D/g, '');
        if (digits) {
            const hasOtherChars = val.replace(/[\d\s₽.,руб\.rubRUB]/gi, '').trim();
            if (!hasOtherChars) {
                const num = parseInt(digits, 10);
                return num.toLocaleString('ru-RU') + ' ₽';
            }
        }
        return val;
    }

    // Container for quick action buttons under price field
    const helperContainer = document.createElement('div');
    helperContainer.className = 'price-helper-bar';
    helperContainer.style.cssText = 'display: flex; align-items: center; gap: 8px; margin-top: 8px; flex-wrap: wrap;';

    const rubleBtn = document.createElement('button');
    rubleBtn.type = 'button';
    rubleBtn.innerText = '+ ₽ (Добавить знак рубля)';
    rubleBtn.style.cssText = 'background: rgba(197, 160, 89, 0.15); border: 1px solid #c5a059; color: #dfb279; font-size: 0.8rem; padding: 4px 10px; border-radius: 4px; font-weight: 500; cursor: pointer; transition: all 0.2s;';
    rubleBtn.onmouseover = function() { this.style.background = '#c5a059'; this.style.color = '#000'; };
    rubleBtn.onmouseout = function() { this.style.background = 'rgba(197, 160, 89, 0.15)'; this.style.color = '#dfb279'; };

    const requestBtn = document.createElement('button');
    requestBtn.type = 'button';
    requestBtn.innerText = 'По запросу';
    requestBtn.style.cssText = 'background: rgba(255, 255, 255, 0.05); border: 1px solid rgba(255, 255, 255, 0.15); color: #cbd5e1; font-size: 0.8rem; padding: 4px 10px; border-radius: 4px; font-weight: 500; cursor: pointer; transition: all 0.2s;';
    requestBtn.onmouseover = function() { this.style.background = 'rgba(255, 255, 255, 0.12)'; this.style.color = '#fff'; };
    requestBtn.onmouseout = function() { this.style.background = 'rgba(255, 255, 255, 0.05)'; this.style.color = '#cbd5e1'; };

    const hintSpan = document.createElement('span');
    hintSpan.style.cssText = 'font-size: 0.78rem; color: #8c939d; margin-left: 6px;';
    hintSpan.innerHTML = 'Подсказка: на клавиатуре Windows знак рубля вводится через <strong>Правый Alt + 8</strong>';

    rubleBtn.addEventListener('click', function(e) {
        e.preventDefault();
        if (priceInput.value) {
            priceInput.value = formatPriceVal(priceInput.value);
            if (!priceInput.value.includes('₽') && !/запрос/i.test(priceInput.value)) {
                priceInput.value = priceInput.value.trim() + ' ₽';
            }
        } else {
            priceInput.value = '₽';
        }
        priceInput.focus();
    });

    requestBtn.addEventListener('click', function(e) {
        e.preventDefault();
        priceInput.value = 'По запросу';
        priceInput.focus();
    });

    // Auto-format on input blur (if digits entered without ruble sign)
    priceInput.addEventListener('blur', function() {
        if (priceInput.value) {
            priceInput.value = formatPriceVal(priceInput.value);
        }
    });

    helperContainer.appendChild(rubleBtn);
    helperContainer.appendChild(requestBtn);
    helperContainer.appendChild(hintSpan);

    priceInput.parentNode.appendChild(helperContainer);
}
