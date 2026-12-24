/**
 * POPYKIN ATELIER & FIT-OUT PRODUCTION — INTERACTIVE JAVASCRIPT
 * Multi-Step B2B Quiz Funnel, Sample Box Order, Modals, Lightbox
 */

const DEFAULT_TELEGRAM_DIRECT_URL = 'https://t.me/moibeliyden1';

function normalizeTelegramBaseUrl(rawUrl) {
    const cleaned = String(rawUrl || '').split('?')[0].split('#')[0].trim();
    if (!cleaned || /equipage_studio/i.test(cleaned)) {
        return DEFAULT_TELEGRAM_DIRECT_URL;
    }
    if (cleaned.startsWith('https://t.me/') || cleaned.startsWith('http://t.me/')) {
        return cleaned.replace(/^http:\/\//i, 'https://');
    }
    return DEFAULT_TELEGRAM_DIRECT_URL;
}

function buildTelegramPrefillUrl(messageText, baseUrl) {
    const cleanBase = normalizeTelegramBaseUrl(baseUrl);
    const cleanText = String(messageText || '').trim().slice(0, 1500);
    if (!cleanText) {
        return cleanBase;
    }
    return `${cleanBase}?text=${encodeURIComponent(cleanText)}`;
}

function formatLeadDraftForTelegram(intro, fields) {
    const lines = [];
    const header = String(intro || 'Здравствуйте! Заявка с сайта ЭКИПАЖ.').trim();
    if (header) {
        lines.push(header);
    }
    if (Array.isArray(fields)) {
        fields.forEach(([label, value]) => {
            const cleanValue = String(value || '').trim();
            if (cleanValue) {
                lines.push(`${label}: ${cleanValue}`);
            }
        });
    }
    return lines.join('\n');
}

function ensureTelegramHandoffContainer(parentEl, containerId, insertBeforeEl) {
    if (!parentEl) return null;
    let container = document.getElementById(containerId);
    if (!container) {
        container = document.createElement('div');
        container.id = containerId;
        container.className = 'tg-handoff-panel';
        container.style.cssText = 'display: none; background: var(--bg-secondary); border: 1px solid var(--border-active); border-radius: var(--radius-sm); padding: 1.25rem; text-align: center; margin-top: 0.75rem;';
        if (insertBeforeEl && insertBeforeEl.parentElement === parentEl) {
            parentEl.insertBefore(container, insertBeforeEl);
        } else {
            parentEl.appendChild(container);
        }
    }
    return container;
}

function resetTelegramHandoffState(containerEl, formEl) {
    if (containerEl) {
        containerEl.replaceChildren();
        containerEl.style.display = 'none';
    }
    if (formEl) {
        formEl.style.display = '';
    }
}

function renderTelegramHandoffPanel(containerEl, options) {
    if (!containerEl) return;
    const opts = options || {};
    if (opts.formEl) {
        opts.formEl.style.display = 'none';
    }
    containerEl.replaceChildren();

    const titleEl = document.createElement('div');
    titleEl.style.cssText = 'font-family: var(--font-heading); font-size: 1.15rem; font-weight: 700; color: var(--text-main); margin-bottom: 0.45rem;';
    titleEl.textContent = opts.heading || 'Заявка сохранена на сайте';
    containerEl.appendChild(titleEl);

    const descEl = document.createElement('p');
    descEl.style.cssText = 'font-size: 0.9rem; color: var(--text-muted); line-height: 1.55; margin: 0 0 1rem;';
    descEl.textContent = opts.subtitle || 'Нажмите кнопку ниже — откроется чат в Telegram с уже набранным текстом. Останется только нажать «Отправить».';
    containerEl.appendChild(descEl);

    const actionsEl = document.createElement('div');
    actionsEl.style.cssText = 'display: flex; gap: 0.65rem; justify-content: center; flex-wrap: wrap;';

    const tgLink = document.createElement('a');
    tgLink.href = buildTelegramPrefillUrl(opts.telegramText, opts.baseUrl);
    tgLink.target = '_blank';
    tgLink.rel = 'noopener';
    tgLink.className = 'btn btn-primary';
    tgLink.style.textDecoration = 'none';
    tgLink.textContent = opts.buttonText || 'Открыть Telegram с готовым текстом';
    actionsEl.appendChild(tgLink);

    if (opts.maxUrl) {
        const maxLink = document.createElement('a');
        maxLink.href = opts.maxUrl;
        maxLink.target = '_blank';
        maxLink.rel = 'noopener';
        maxLink.className = 'btn btn-secondary';
        maxLink.style.textDecoration = 'none';
        maxLink.textContent = 'Чат в MAX';
        actionsEl.appendChild(maxLink);
    }

    if (typeof opts.onDone === 'function') {
        const doneBtn = document.createElement('button');
        doneBtn.type = 'button';
        doneBtn.className = 'btn btn-secondary';
        doneBtn.textContent = opts.doneText || 'Закрыть';
        doneBtn.addEventListener('click', opts.onDone);
        actionsEl.appendChild(doneBtn);
    }

    containerEl.appendChild(actionsEl);
    containerEl.style.display = 'block';
}

window.buildTelegramPrefillUrl = buildTelegramPrefillUrl;
window.formatLeadDraftForTelegram = formatLeadDraftForTelegram;
window.renderTelegramHandoffPanel = renderTelegramHandoffPanel;
window.resetTelegramHandoffState = resetTelegramHandoffState;

document.addEventListener('DOMContentLoaded', () => {
    // 1. Header scroll effect
    const header = document.querySelector('.header');
    window.addEventListener('scroll', () => {
        if (window.scrollY > 50) {
            header.classList.add('scrolled');
        } else {
            header.classList.remove('scrolled');
        }
    });

    // 1b. Desktop Dropdown Touch & Click Support
    const dropdownItems = document.querySelectorAll('.nav-item.has-dropdown');
    dropdownItems.forEach(item => {
        const toggle = item.querySelector('.dropdown-toggle');
        if (toggle) {
            toggle.addEventListener('click', (e) => {
                if (window.innerWidth > 1080 && 'ontouchstart' in window) {
                    e.preventDefault();
                    item.classList.toggle('open');
                }
            });
        }
    });

    document.addEventListener('click', (e) => {
        if (!e.target.closest('.nav-item.has-dropdown')) {
            dropdownItems.forEach(item => item.classList.remove('open'));
        }
    });

    // 2. Mobile Menu Toggle ("Три полосочки") - harmonized with base.html controller
    if (!window.toggleMobileDrawer) {
        window.openMobileDrawer = function() {
            const drawer = document.getElementById('mobileDrawer') || document.querySelector('.mobile-drawer');
            if (drawer) {
                drawer.classList.add('active');
                document.body.classList.add('drawer-open');
            }
        };

        window.closeMobileDrawer = function() {
            const drawer = document.getElementById('mobileDrawer') || document.querySelector('.mobile-drawer');
            if (drawer) {
                drawer.classList.remove('active');
                document.body.classList.remove('drawer-open');
            }
        };

        window.toggleMobileDrawer = function(e) {
            if (e && e.preventDefault) e.preventDefault();
            if (e && e.stopPropagation) e.stopPropagation();
            const drawer = document.getElementById('mobileDrawer') || document.querySelector('.mobile-drawer');
            if (drawer && drawer.classList.contains('active')) {
                window.closeMobileDrawer();
            } else {
                window.openMobileDrawer();
            }
        };

        const burgerBtn = document.getElementById('burgerBtn') || document.querySelector('.burger-btn');
        const mobileDrawer = document.getElementById('mobileDrawer') || document.querySelector('.mobile-drawer');
        const drawerBackdrop = document.getElementById('drawerBackdrop');
        const drawerClose = document.getElementById('drawerClose');

        if (burgerBtn) burgerBtn.onclick = window.toggleMobileDrawer;
        if (drawerClose) drawerClose.onclick = function(e) { if (e && e.preventDefault) e.preventDefault(); window.closeMobileDrawer(); };
        if (drawerBackdrop) drawerBackdrop.onclick = function(e) { if (e && e.preventDefault) e.preventDefault(); window.closeMobileDrawer(); };
        if (mobileDrawer) {
            mobileDrawer.addEventListener('click', (e) => {
                const link = e.target.closest('a');
                if (!link) return;
                if (e.button !== 0 || e.ctrlKey || e.metaKey) return;
                const href = link.getAttribute('href');
                if (!href || href === '#' || href === 'javascript:void(0)') return;
                if (href.startsWith('tel:') || href.startsWith('mailto:') || link.target === '_blank') {
                    setTimeout(window.closeMobileDrawer, 300);
                    return;
                }
                if (href.startsWith('#')) {
                    window.closeMobileDrawer();
                    const targetEl = document.querySelector(href);
                    if (targetEl) {
                        e.preventDefault();
                        targetEl.scrollIntoView({ behavior: 'smooth' });
                    }
                    return;
                }
                e.preventDefault();
                window.closeMobileDrawer();
                window.location.href = href;
            });
        }
    }

    // Close on Escape key
    document.addEventListener('keydown', (e) => {
        const drawer = document.getElementById('mobileDrawer') || document.querySelector('.mobile-drawer');
        if (e.key === 'Escape' && drawer && drawer.classList.contains('active')) {
            window.closeMobileDrawer();
        }
    });

    // 3. B2B Multi-Step Quiz (Natalia's Lead Machine)
    initQuiz();

    // 4. Sample Box Modal
    initSampleBoxModal();

    // 5. Lightbox for Artworks & Projects
    initLightbox();

    // 6. Architectural Hero Showcase Slider
    initHeroSlider();

    // 7. Live Wall Area Calculator (Goldshell Style)
    initLiveWallCalculator();

    // 8. Free Art Fitting in Interior Modal
    initArtFittingModal();

    // 9. Floating Quick Contact Assistant
    initFloatingQuickContact();

    // 10. Atelier Video Reel Modal
    initVideoReelModal();

    // 11. General Contact Modal ("Связаться с нами")
    initGeneralContactModal();

    // 12. Universal Modal Closer (Button, Backdrop, Escape)
    initUniversalModalCloser();

    // 13. Universal Phone Mask (+7 (XXX) XXX-XX-XX)
    initPhoneMask();

    // 14. Restoration Showcase Slider
    initRestorationSlider();

    // 15. Universal Analytics Click Tracking (Messengers, Phone)
    initUniversalClickTracking();

    // 16. About Us Photo Window Slider
    initAboutPhotoWindow();

    // 17. Cookie & Technical Data Notice Banner
    initCookieConsentBanner();

    // 18. Photo Zoom Lightbox for detailed coating & artwork inspection
    initPhotoZoomLightbox();

    // 19. Homepage 3-Direction Auto-Sliders (4s interval)
    initDirectionSliders();
});

// Analytics Goal Dispatcher (Yandex.Metrika)
window.triggerGoal = function(goalName, params) {
    try {
        if (typeof ym === 'function') {
            const counterId = window.__ym_counter_id;
            if (counterId) {
                ym(counterId, 'reachGoal', goalName, params);
            }
        }
        console.log(`[Analytics Metrika] Goal reached: "${goalName}"`, params || {});
    } catch (e) {
        console.warn('Analytics goal dispatch warning:', e);
    }
};

// Universal Click Tracking for Direct Conversions
function initUniversalClickTracking() {
    document.addEventListener('click', (e) => {
        const link = e.target.closest('a');
        if (!link) return;

        const href = link.getAttribute('href') || '';
        
        // 1. Telegram clicks
        if (href.includes('t.me')) {
            window.triggerGoal('click_telegram', { href });
        }
        // 2. MAX messenger clicks
        else if (href.includes('max.ru') || link.classList.contains('max-btn') || link.innerText.toLowerCase().includes('max')) {
            window.triggerGoal('click_messenger_max', { href });
        }
        // 3. Direct Phone call clicks
        else if (href.startsWith('tel:')) {
            window.triggerGoal('click_phone', { phone: href.replace('tel:', '') });
        }
    });
}

// Shared 152-FZ & 38-FZ consent collector
function collectConsentFlags(form) {
    const pdBox = form ? form.querySelector('input[name="pd_consent"]') : null;
    const mktBox = form ? form.querySelector('input[name="marketing_consent"]') : null;
    return {
        pd_consent: pdBox ? Boolean(pdBox.checked) : true,
        marketing_consent: mktBox ? Boolean(mktBox.checked) : false,
    };
}

// Universal Modal Closer
function initUniversalModalCloser() {
    document.querySelectorAll('.modal-close').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            const modal = btn.closest('.modal-backdrop');
            if (modal) {
                modal.classList.remove('active');
                document.body.classList.remove('drawer-open');
            }
        });
    });

    document.querySelectorAll('.modal-backdrop').forEach(backdrop => {
        backdrop.addEventListener('click', (e) => {
            if (e.target === backdrop) {
                backdrop.classList.remove('active');
                document.body.classList.remove('drawer-open');
            }
        });
    });

    document.addEventListener('keydown', (e) => {
        if (e.key === 'Escape') {
            document.querySelectorAll('.modal-backdrop.active').forEach(m => {
                m.classList.remove('active');
            });
            document.body.classList.remove('drawer-open');
        }
    });
}

// Safe URL check for dynamically loaded media, posters, iframes, and case links
function isSafeMediaUrl(url) {
    if (!url || typeof url !== 'string') return false;
    const trimmed = url.trim();
    if (!trimmed || trimmed.startsWith('//')) return false;
    if (trimmed.startsWith('/')) return true;
    try {
        const parsed = new URL(trimmed, window.location.origin);
        return parsed.protocol === 'https:' || parsed.protocol === 'http:';
    } catch (e) {
        return false;
    }
}

// Toast notification helper (strictly textContent to prevent DOM XSS)
function showToast(message, isSuccess = true) {
    let toast = document.getElementById('toastNotification');
    if (!toast) {
        toast = document.createElement('div');
        toast.id = 'toastNotification';
        toast.className = 'toast-msg';
        document.body.appendChild(toast);
    }
    toast.replaceChildren();
    const iconSpan = document.createElement('span');
    iconSpan.style.color = isSuccess ? 'var(--accent-gold)' : '#ff4d4f';
    iconSpan.style.fontSize = '1.2rem';
    iconSpan.textContent = isSuccess ? '✓' : '⚠';
    const textSpan = document.createElement('span');
    textSpan.textContent = message == null ? '' : String(message);
    toast.appendChild(iconSpan);
    toast.appendChild(textSpan);
    toast.classList.add('show');
    setTimeout(() => {
        toast.classList.remove('show');
    }, 4500);
}

// B2B Quiz Logic
function initQuiz() {
    const quizEl = document.getElementById('b2bQuiz');
    if (!quizEl) return;

    let currentStep = 1;
    const totalSteps = 4;

    const quizData = {
        object_type: 'Предприятие / Завод (АБК, цеха)',
        area_range: '1500–5000 м²',
        service_needed: 'Комплексный fit-out под ключ',
        timeline: 'В течение 1-3 месяцев',
        estimated_cost: 'от 18 000 000 ₽',
        name: '',
        company: '',
        phone: '',
        email: '',
        message: ''
    };

    const stepElements = quizEl.querySelectorAll('.quiz-step');
    const progressFill = quizEl.querySelector('.quiz-progress-fill');
    const stepCounter = quizEl.querySelector('.quiz-step-counter');

    // Update Step UI
    function updateStep() {
        stepElements.forEach((el, idx) => {
            el.style.display = (idx + 1 === currentStep) ? 'block' : 'none';
        });

        if (progressFill) {
            const percent = (currentStep / totalSteps) * 100;
            progressFill.style.width = `${percent}%`;
        }

        if (stepCounter) {
            stepCounter.textContent = `Шаг ${currentStep} из ${totalSteps}`;
        }

        // Update estimated preview on step 4
        if (currentStep === 4) {
            calculateEstimate();
        }
    }

    // Option selection
    quizEl.querySelectorAll('.quiz-option').forEach(opt => {
        opt.addEventListener('click', () => {
            const parent = opt.closest('.quiz-options-grid');
            parent.querySelectorAll('.quiz-option').forEach(o => o.classList.remove('selected'));
            opt.classList.add('selected');

            const key = opt.dataset.key;
            const val = opt.dataset.value;
            if (key && val) {
                quizData[key] = val;
            }
        });
    });

    // Next button
    quizEl.querySelectorAll('.btn-quiz-next').forEach(btn => {
        btn.addEventListener('click', () => {
            if (currentStep < totalSteps) {
                currentStep++;
                updateStep();
            }
        });
    });

    // Prev button
    quizEl.querySelectorAll('.btn-quiz-prev').forEach(btn => {
        btn.addEventListener('click', () => {
            if (currentStep > 1) {
                currentStep--;
                updateStep();
            }
        });
    });

    // Estimate calculation formula
    function calculateEstimate() {
        let baseRate = 12000; // base rub/sqm for commercial
        if (quizData.object_type.includes('Отель')) baseRate = 18000;
        if (quizData.object_type.includes('Офис')) baseRate = 15000;
        if (quizData.object_type.includes('Резиденция')) baseRate = 28000;

        let sqm = 1000;
        if (quizData.area_range.includes('500 м²')) sqm = 400;
        if (quizData.area_range.includes('500–1500')) sqm = 1000;
        if (quizData.area_range.includes('1500–5000')) sqm = 3000;
        if (quizData.area_range.includes('5000')) sqm = 7000;

        const est = (baseRate * sqm).toLocaleString('ru-RU');
        quizData.estimated_cost = `от ${est} ₽`;

        const estEl = quizEl.querySelector('.quiz-estimate-val');
        if (estEl) {
            estEl.textContent = quizData.estimated_cost;
        }
    }

    // Submit Quiz Form
    const quizForm = quizEl.querySelector('#quizContactForm');
    if (quizForm) {
        quizForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = quizForm.querySelector('button[type="submit"]');
            submitBtn.disabled = true;
            submitBtn.textContent = 'Отправка расчета...';

            quizData.name = quizForm.querySelector('input[name="name"]').value;
            quizData.company = quizForm.querySelector('input[name="company"]').value;
            quizData.phone = quizForm.querySelector('input[name="phone"]').value;
            quizData.email = quizForm.querySelector('input[name="email"]').value;
            quizData.message = quizForm.querySelector('textarea[name="message"]').value;
            quizData.website_check = quizForm.querySelector('input[name="website_check"]')?.value || '';
            Object.assign(quizData, collectConsentFlags(quizForm));

            let res;
            try {
                // GitHub Pages Demo Mode: Return simulated success if on static host
                if (window.location.hostname.includes('github.io') || window.location.protocol === 'file:') {
                    await new Promise(r => setTimeout(r, 600));
                    res = { success: true };
                } else {
                    const response = await fetch('/api/quiz-lead/', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': getCsrfToken()
                        },
                        body: JSON.stringify(quizData)
                    });
                    res = await response.json();
                }
                if (res.success) {
                    window.triggerGoal('lead_fitout_quiz', { cost: quizData.estimated_cost });
                    const quizTgText = formatLeadDraftForTelegram('Здравствуйте! Расчёт стоимости объекта с сайта ЭКИПАЖ.', [
                        ['Тип объекта', quizData.object_type],
                        ['Площадь', quizData.area_range],
                        ['Покрытие', quizData.finish_tier],
                        ['Сроки', quizData.timeline],
                        ['Ориентировочная смета', quizData.estimated_cost],
                        ['Имя', quizData.name],
                        ['Компания', quizData.company],
                        ['Телефон', quizData.phone],
                        ['Email', quizData.email],
                        ['Комментарий', quizData.message],
                    ]);
                    const bodyWrap = quizEl.querySelector('.quiz-body-wrap');
                    bodyWrap.innerHTML = `
                        <div style="text-align: center; padding: 3rem 1rem;">
                            <div style="width: 70px; height: 70px; border-radius: 50%; background: rgba(197, 155, 109, 0.15); border: 2px solid var(--accent-gold); display: flex; align-items: center; justify-content: center; margin: 0 auto 1.5rem; font-size: 2rem; color: var(--accent-gold);">✓</div>
                            <h3 style="font-size: 2.2rem; color: #fff; margin-bottom: 1rem;">Расчет объекта успешно сформирован!</h3>
                            <p style="font-size: 1.1rem; color: var(--text-muted); max-width: 580px; margin: 0 auto 2rem; line-height: 1.7;">
                                Предварительная смета: <strong class="quiz-result-cost" style="color: var(--accent-gold);"></strong>.<br>
                                Заявка сохранена. Руководитель B2B-направления <strong>Наталия</strong> свяжется с вами по номеру <strong class="quiz-result-phone"></strong>, либо вы можете сразу отправить готовый расчёт ей в Telegram.
                            </p>
                            <div style="display: flex; gap: 0.85rem; justify-content: center; flex-wrap: wrap;">
                                <a href="#" target="_blank" rel="noopener" class="btn btn-primary quiz-tg-handoff">Открыть Telegram с готовым текстом</a>
                                <a href="/" class="btn btn-secondary">Вернуться на главную</a>
                            </div>
                        </div>
                    `;
                    const costEl = bodyWrap.querySelector('.quiz-result-cost');
                    const phoneEl = bodyWrap.querySelector('.quiz-result-phone');
                    const tgHandoffEl = bodyWrap.querySelector('.quiz-tg-handoff');
                    if (costEl) costEl.textContent = quizData.estimated_cost || '';
                    if (phoneEl) phoneEl.textContent = quizData.phone || '';
                    if (tgHandoffEl) tgHandoffEl.href = buildTelegramPrefillUrl(quizTgText);
                    showToast('Заявка на расчет объекта принята!');
                } else {
                    showToast(res.error || 'Ошибка при отправке', false);
                    submitBtn.disabled = false;
                    submitBtn.textContent = 'Получить смету и ТКП';
                }
            } catch (err) {
                showToast('Ошибка соединения с сервером', false);
                submitBtn.disabled = false;
                submitBtn.textContent = 'Получить смету и ТКП';
            }
        });
    }

    updateStep();
}

// Sample Box Modal
function initSampleBoxModal() {
    const modal = document.getElementById('sampleBoxModal');
    const openBtns = document.querySelectorAll('.btn-open-samplebox');
    if (!modal) return;

    const form = modal.querySelector('#sampleBoxForm');
    const sampleSuccessPanel = form ? ensureTelegramHandoffContainer(form.parentElement, 'sampleBoxTgSuccess', form) : null;

    openBtns.forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            resetTelegramHandoffState(sampleSuccessPanel, form);
            modal.classList.add('active');
        });
    });

    const closeBtn = modal.querySelector('.modal-close');
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            modal.classList.remove('active');
        });
    }

    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
        }
    });

    if (form) {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const btn = form.querySelector('button[type="submit"]');
            btn.disabled = true;
            btn.textContent = 'Оформление...';

            const consents = collectConsentFlags(form);
            if (!consents.pd_consent) {
                showToast('Пожалуйста, подтвердите согласие на обработку персональных данных', false);
                btn.disabled = false;
                btn.textContent = 'Заказать кейс образцов';
                return;
            }
            const payload = {
                name: form.querySelector('input[name="name"]').value,
                company: form.querySelector('input[name="company"]').value,
                phone: form.querySelector('input[name="phone"]').value,
                address: form.querySelector('input[name="address"]').value,
                website_check: form.querySelector('input[name="website_check"]')?.value || '',
                pd_consent: consents.pd_consent,
                marketing_consent: consents.marketing_consent,
            };

            let res;
            try {
                // GitHub Pages Demo Mode: Return simulated success if on static host
                if (window.location.hostname.includes('github.io') || window.location.protocol === 'file:') {
                    await new Promise(r => setTimeout(r, 600));
                    res = { success: true };
                } else {
                    const response = await fetch('/api/sample-box/', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': getCsrfToken()
                        },
                        body: JSON.stringify(payload)
                    });
                    res = await response.json();
                }
                if (res.success) {
                    window.triggerGoal('lead_sample_box');
                    const tgText = formatLeadDraftForTelegram('Здравствуйте! Заказываю кейс с образцами фактур ЭКИПАЖ.', [
                        ['Имя', payload.name],
                        ['Бюро / Компания', payload.company],
                        ['Телефон', payload.phone],
                        ['Адрес доставки', payload.address],
                    ]);
                    showToast('Кейс с образцами успешно заказан!');
                    form.reset();
                    if (sampleSuccessPanel) {
                        renderTelegramHandoffPanel(sampleSuccessPanel, {
                            formEl: form,
                            heading: 'Запрос на кейс образцов сохранён',
                            subtitle: 'Нажмите кнопку ниже — откроется Telegram с готовым текстом заказа, останется нажать «Отправить».',
                            telegramText: tgText,
                            onDone: () => modal.classList.remove('active'),
                        });
                    } else {
                        modal.classList.remove('active');
                    }
                } else {
                    showToast(res.error || 'Ошибка отправки', false);
                }
            } catch (e) {
                showToast('Ошибка сети', false);
            } finally {
                btn.disabled = false;
                btn.textContent = 'Заказать кейс образцов';
            }
        });
    }
}

// Lightbox for Artwork Details
function initLightbox() {
    const modal = document.getElementById('artworkModal');
    if (!modal) return;

    const artForm = modal.querySelector('#artInquiryForm');
    const artSuccessPanel = artForm ? ensureTelegramHandoffContainer(artForm.parentElement, 'artInquiryTgSuccess', artForm) : null;

    document.querySelectorAll('.btn-view-artwork').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            resetTelegramHandoffState(artSuccessPanel, artForm);
            const title = btn.dataset.title || '';
            const medium = btn.dataset.medium || '';
            const dimensions = btn.dataset.dimensions || '';
            const price = btn.dataset.price || '';
            const desc = btn.dataset.desc || '';
            const img = btn.dataset.img || '';

            modal.querySelector('.art-modal-title').textContent = title;
            modal.querySelector('.art-modal-medium').textContent = medium;
            modal.querySelector('.art-modal-dim').textContent = dimensions;
            modal.querySelector('.art-modal-price').textContent = price;
            modal.querySelector('.art-modal-desc').textContent = desc;
            modal.querySelector('.art-modal-img').src = img;

            const inputTitle = modal.querySelector('#artModalInputTitle');
            if (inputTitle) inputTitle.value = title;

            modal.classList.add('active');
        });
    });

    // Handle Art Inquiry Form
    if (artForm) {
        artForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const btn = artForm.querySelector('button[type="submit"]');
            btn.disabled = true;
            btn.textContent = 'Отправка...';

            const consents = collectConsentFlags(artForm);
            if (!consents.pd_consent) {
                showToast('Пожалуйста, подтвердите согласие на обработку персональных данных', false);
                btn.disabled = false;
                btn.textContent = 'Забронировать работу';
                return;
            }
            const payload = {
                name: artForm.querySelector('input[name="name"]').value,
                phone: artForm.querySelector('input[name="phone"]').value,
                service_needed: `Бронирование картины/керамики: ${modal.querySelector('#artModalInputTitle').value}`,
                source: 'art_inquiry',
                object_type: 'Частная коллекция',
                website_check: artForm.querySelector('input[name="website_check"]')?.value || '',
                pd_consent: consents.pd_consent,
                marketing_consent: consents.marketing_consent,
            };

            let res;
            try {
                // GitHub Pages Demo Mode: Return simulated success if on static host
                if (window.location.hostname.includes('github.io') || window.location.protocol === 'file:') {
                    await new Promise(r => setTimeout(r, 600));
                    res = { success: true };
                } else {
                    const response = await fetch('/api/quiz-lead/', {
                        method: 'POST',
                        headers: {
                            'Content-Type': 'application/json',
                            'X-CSRFToken': getCsrfToken()
                        },
                        body: JSON.stringify(payload)
                    });
                    res = await response.json();
                }
                if (res.success) {
                    window.triggerGoal('lead_art_booking');
                    window.triggerGoal('lead_art_fitting');
                    const artworkTitle = modal.querySelector('#artModalInputTitle')?.value || '';
                    const tgText = formatLeadDraftForTelegram('Здравствуйте! Интересует бронирование работы из галереи ЭКИПАЖ.', [
                        ['Работа', artworkTitle],
                        ['Имя', payload.name],
                        ['Телефон', payload.phone],
                    ]);
                    showToast('Запрос на бронирование сохранён!');
                    artForm.reset();
                    if (artSuccessPanel) {
                        renderTelegramHandoffPanel(artSuccessPanel, {
                            formEl: artForm,
                            heading: 'Запрос на бронирование сохранён',
                            subtitle: 'Нажмите кнопку ниже — откроется Telegram с названием выбранной работы и вашими контактами.',
                            telegramText: tgText,
                            onDone: () => modal.classList.remove('active'),
                        });
                    } else {
                        modal.classList.remove('active');
                    }
                } else {
                    showToast(res.error || 'Ошибка бронирования', false);
                }
            } catch (err) {
                showToast('Ошибка сети при отправке', false);
            } finally {
                btn.disabled = false;
                btn.textContent = 'Забронировать работу';
            }
        });
    }

    const closeBtn = modal.querySelector('.modal-close');
    if (closeBtn) {
        closeBtn.addEventListener('click', () => modal.classList.remove('active'));
    }
    modal.addEventListener('click', (e) => {
        if (e.target === modal) modal.classList.remove('active');
    });
}

// CSRF Token Helper (cookie-first so cached pages stay valid)
function getCsrfToken() {
    const cookie = document.cookie.split('; ').find(row => row.startsWith('csrftoken='));
    if (cookie) return decodeURIComponent(cookie.split('=')[1] || '');
    const meta = document.querySelector('meta[name="csrf-token"]');
    return meta ? (meta.getAttribute('content') || '') : '';
}

// 6. Architectural Hero Showcase Slider
function initHeroSlider() {
    const slides = document.querySelectorAll('.hero-slide');
    if (!slides.length) return;

    const slideNumEl = document.getElementById('heroSlideNum');
    const slideCatEl = document.getElementById('heroSlideCat');
    const slideTitleEl = document.getElementById('heroSlideTitle');
    const slideMetaEl = document.getElementById('heroSlideMeta');
    const progressBar = document.getElementById('heroProgressBar');
    const prevBtn = document.getElementById('heroPrevBtn');
    const nextBtn = document.getElementById('heroNextBtn');
    const cardEl = document.querySelector('.hero-project-card');

    const slideData = [
        {
            num: '01',
            cat: 'Лаборатория фактур & Рельефы',
            title: 'Авторские минеральные поверхности и арт-декор',
            meta: 'Собственная лаборатория • Барельефы, микроцемент, латунь'
        },
        {
            num: '02',
            cat: 'Корпоративные Штаб-квартиры',
            title: 'Представительский офис «ПромХолдинг»',
            meta: '4 200 м² • Москва-Сити • Fit-out под ключ со сдачей СРО'
        },
        {
            num: '03',
            cat: 'Гостиничный сектор (HoReCa 5*)',
            title: 'Премиальный атриум и лаунж гранд-отеля',
            meta: 'Скульптурные криволинейные объемы лобби, акустические панели'
        },
        {
            num: '04',
            cat: 'Музейное искусство & Private Collection',
            title: 'Оригинальные полотна Александра Попыкина',
            meta: 'Фактурная живопись на холсте и керамика в представительские интерьеры'
        }
    ];

    let currentIndex = 0;

    function goToSlide(index) {
        slides[currentIndex].classList.remove('active');
        currentIndex = (index + slides.length) % slides.length;
        slides[currentIndex].classList.add('active');

        if (slideNumEl) slideNumEl.textContent = slideData[currentIndex].num;
        if (slideCatEl) slideCatEl.textContent = slideData[currentIndex].cat;
        if (slideTitleEl) slideTitleEl.textContent = slideData[currentIndex].title;
        if (slideMetaEl) slideMetaEl.textContent = slideData[currentIndex].meta;

        if (progressBar) {
            progressBar.style.width = (((currentIndex + 1) / slides.length) * 100) + '%';
        }
    }

    if (prevBtn) {
        prevBtn.addEventListener('click', (e) => {
            e.preventDefault();
            goToSlide(currentIndex - 1);
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', (e) => {
            e.preventDefault();
            goToSlide(currentIndex + 1);
        });
    }

    if (progressBar) {
        progressBar.style.width = (((currentIndex + 1) / slides.length) * 100) + '%';
    }
}

// 7. Live Wall Area Calculator (Goldshell Style)
function initLiveWallCalculator() {
    const materialsGrid = document.getElementById('materialsGrid');
    const wallAreaInput = document.getElementById('wallAreaInput');
    const wallAreaSlider = document.getElementById('wallAreaSlider');
    const calcSelectedName = document.getElementById('calcSelectedName');
    const calcSelectedDesc = document.getElementById('calcSelectedDesc');
    const ledgerMaterialCost = document.getElementById('ledgerMaterialCost');
    const ledgerWorkCost = document.getElementById('ledgerWorkCost');
    const ledgerDuration = document.getElementById('ledgerDuration');
    const ledgerTotalPrice = document.getElementById('ledgerTotalPrice');
    const btnFixCalcLead = document.getElementById('btnFixCalcLead');

    if (!materialsGrid || !wallAreaInput) return;

    const firstCard = materialsGrid.querySelector('.material-card.active') || materialsGrid.querySelector('.material-card');
    let selectedName = firstCard ? firstCard.getAttribute('data-name') : 'Минеральная фактурная штукатурка';
    let selectedPriceSqm = firstCard ? (parseInt(firstCard.getAttribute('data-price-sqm'), 10) || 4200) : 4200;
    let selectedDesc = firstCard ? firstCard.getAttribute('data-desc') : 'Природные минеральные компоненты.';
    let selectedRatio = firstCard ? (parseFloat(firstCard.getAttribute('data-ratio')) || 0.35) : 0.35;
    let area = parseInt(wallAreaInput.value, 10) || 45;

    function formatNumber(num) {
        return num.toString().replace(/\B(?=(\d{3})+(?!\d))/g, '\u00A0') + '\u00A0₽';
    }

    function recalculate() {
        area = Math.max(5, Math.min(2500, parseInt(wallAreaInput.value, 10) || 10));
        
        const total = area * selectedPriceSqm;
        const matCost = Math.round(total * selectedRatio);
        const workCost = total - matCost;

        let duration = '3–5\u00A0дней';
        if (area < 25) duration = '2–3\u00A0дня';
        else if (area <= 60) duration = '3–5\u00A0дней';
        else if (area <= 150) duration = '5–8\u00A0дней';
        else duration = '8–14\u00A0дней';

        if (ledgerMaterialCost) ledgerMaterialCost.textContent = formatNumber(matCost);
        if (ledgerWorkCost) ledgerWorkCost.textContent = formatNumber(workCost);
        if (ledgerDuration) ledgerDuration.textContent = duration;
        if (ledgerTotalPrice) ledgerTotalPrice.textContent = formatNumber(total);
    }

    // Initial calculation on load
    recalculate();

    // Material card selection
    const cards = materialsGrid.querySelectorAll('.material-card');
    cards.forEach(card => {
        card.addEventListener('click', () => {
            cards.forEach(c => c.classList.remove('active'));
            card.classList.add('active');

            selectedName = card.getAttribute('data-name');
            selectedPriceSqm = parseInt(card.getAttribute('data-price-sqm'), 10) || 4200;
            selectedDesc = card.getAttribute('data-desc');
            selectedRatio = parseFloat(card.getAttribute('data-ratio')) || 0.35;

            if (calcSelectedName) calcSelectedName.textContent = selectedName;
            if (calcSelectedDesc) calcSelectedDesc.textContent = selectedDesc;

            recalculate();
        });
    });

    // Material selection from catalog cards in materials-catalog-grid
    document.querySelectorAll('.mat-catalog-btn[href="#calculator"]').forEach(btn => {
        btn.addEventListener('click', () => {
            const slug = btn.getAttribute('data-calc-select');
            if (slug) {
                const targetCard = materialsGrid.querySelector(`.material-card[data-id="${slug}"]`);
                if (targetCard) {
                    targetCard.click();
                }
            }
        });
    });

    // Area slider & number input synchronization
    if (wallAreaSlider && wallAreaInput) {
        wallAreaSlider.addEventListener('input', (e) => {
            wallAreaInput.value = e.target.value;
            recalculate();
        });

        wallAreaInput.addEventListener('input', (e) => {
            const val = parseInt(e.target.value, 10);
            if (!isNaN(val) && val >= 5) {
                if (wallAreaSlider.max < val) {
                    wallAreaSlider.max = Math.max(val, 500);
                }
                wallAreaSlider.value = Math.min(val, 500);
            }
            recalculate();
        });
    }

    const calcLeadForm = document.getElementById('calcLeadForm');
    const calcSuccessPanel = calcLeadForm ? ensureTelegramHandoffContainer(calcLeadForm.parentElement, 'calcLeadTgSuccess', calcLeadForm) : null;

    function syncCalcTelegramHref() {
        const tgBtn = document.getElementById('calcTelegramDirect');
        if (!tgBtn) return;
        const matVal = document.getElementById('calcLeadInputMaterial')?.value || selectedName;
        const areaVal = document.getElementById('calcLeadInputArea')?.value || area;
        const costVal = document.getElementById('calcLeadInputCost')?.value || formatNumber(area * selectedPriceSqm);
        const nameVal = calcLeadForm?.querySelector('input[name="name"]')?.value || '';
        const phoneVal = calcLeadForm?.querySelector('input[name="phone"]')?.value || '';
        const msgVal = calcLeadForm?.querySelector('textarea[name="message"]')?.value || '';
        const tgDraft = formatLeadDraftForTelegram('Здравствуйте! Хочу зафиксировать расчёт сметы на сайте ЭКИПАЖ.', [
            ['Покрытие', matVal],
            ['Площадь стен', areaVal ? `${areaVal} м²` : ''],
            ['Ориентировочная смета', costVal],
            ['Имя', nameVal],
            ['Телефон', phoneVal],
            ['Комментарий', msgVal],
        ]);
        tgBtn.href = buildTelegramPrefillUrl(tgDraft, tgBtn.getAttribute('data-base-href') || DEFAULT_TELEGRAM_DIRECT_URL);
    }

    // Fix calculation & book technologist button
    if (btnFixCalcLead) {
        btnFixCalcLead.addEventListener('click', (e) => {
            e.preventDefault();
            const modal = document.getElementById('calcLeadModal');
            if (!modal) return;

            resetTelegramHandoffState(calcSuccessPanel, calcLeadForm);

            const total = area * selectedPriceSqm;
            const priceStr = formatNumber(total);

            const modalMat = document.getElementById('calcModalMaterial');
            const modalArea = document.getElementById('calcModalArea');
            const modalPrice = document.getElementById('calcModalPrice');
            const inputMat = document.getElementById('calcLeadInputMaterial');
            const inputArea = document.getElementById('calcLeadInputArea');
            const inputCost = document.getElementById('calcLeadInputCost');

            if (modalMat) modalMat.textContent = selectedName;
            if (modalArea) modalArea.textContent = `${area} м²`;
            if (modalPrice) modalPrice.textContent = priceStr;

            if (inputMat) inputMat.value = selectedName;
            if (inputArea) inputArea.value = area;
            if (inputCost) inputCost.value = priceStr;

            syncCalcTelegramHref();
            const maxBtn = document.getElementById('calcMaxDirect');
            if (maxBtn) {
                const baseMax = maxBtn.getAttribute('data-base-href') || maxBtn.href.split('?')[0];
                if (baseMax && baseMax.includes('max.ru')) {
                    maxBtn.href = baseMax;
                }
            }

            modal.classList.add('active');
            document.body.classList.add('drawer-open');
        });
    }

    // Modal submit handler
    if (calcLeadForm) {
        ['input', 'change'].forEach(evtName => {
            calcLeadForm.addEventListener(evtName, syncCalcTelegramHref);
        });
        calcLeadForm.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = calcLeadForm.querySelector('button[type="submit"]');
            const origText = submitBtn.textContent;
            submitBtn.disabled = true;
            submitBtn.textContent = 'Отправка...';

            const consents = collectConsentFlags(calcLeadForm);
            if (!consents.pd_consent) {
                showToast('Пожалуйста, подтвердите согласие на обработку персональных данных', false);
                submitBtn.disabled = false;
                submitBtn.textContent = origText;
                return;
            }
            const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
            const formData = new FormData(calcLeadForm);
            const payload = Object.assign(Object.fromEntries(formData.entries()), consents);

            try {
                const res = await fetch('/api/calculator-lead/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken || ''
                    },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.success) {
                    window.triggerGoal('lead_calculator');
                    const tgBtn = document.getElementById('calcTelegramDirect');
                    const maxBtn = document.getElementById('calcMaxDirect');
                    const tgDraft = formatLeadDraftForTelegram('Здравствуйте! Зафиксировал расчёт сметы на сайте ЭКИПАЖ.', [
                        ['Покрытие', payload.material],
                        ['Площадь стен', payload.area_sqm ? `${payload.area_sqm} м²` : ''],
                        ['Ориентировочная смета', payload.estimated_cost],
                        ['Имя', payload.name],
                        ['Телефон', payload.phone],
                        ['Комментарий', payload.message],
                    ]);
                    showToast(data.message || 'Расчет успешно зафиксирован!');
                    calcLeadForm.reset();
                    const modal = document.getElementById('calcLeadModal');
                    if (calcSuccessPanel && modal) {
                        renderTelegramHandoffPanel(calcSuccessPanel, {
                            formEl: calcLeadForm,
                            heading: 'Расчёт зафиксирован на сайте',
                            subtitle: 'Нажмите кнопку ниже — откроется Telegram с готовыми параметрами расчёта, останется только нажать «Отправить».',
                            telegramText: tgDraft,
                            baseUrl: tgBtn ? tgBtn.getAttribute('data-base-href') : DEFAULT_TELEGRAM_DIRECT_URL,
                            maxUrl: maxBtn ? (maxBtn.getAttribute('data-base-href') || maxBtn.href) : '',
                            onDone: () => {
                                modal.classList.remove('active');
                                document.body.classList.remove('drawer-open');
                            },
                        });
                    } else if (modal) {
                        modal.classList.remove('active');
                        document.body.classList.remove('drawer-open');
                    }
                } else {
                    showToast(data.error || 'Ошибка отправки', false);
                }
            } catch (err) {
                showToast('Ошибка соединения с сервером', false);
            } finally {
                submitBtn.disabled = false;
                submitBtn.textContent = origText;
            }
        });
    }

    // Initial calculation
    recalculate();
}

// 8. Free Art Fitting in Interior Modal
function initArtFittingModal() {
    const modal = document.getElementById('artFittingModal');
    const form = document.getElementById('artFittingForm');
    if (!modal) return;
    const fittingSuccessPanel = form ? ensureTelegramHandoffContainer(form.parentElement, 'artFittingTgSuccess', form) : null;

    // Attach to all trigger buttons
    document.querySelectorAll('.btn-open-fitting').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            resetTelegramHandoffState(fittingSuccessPanel, form);
            const artTitle = btn.getAttribute('data-title');
            if (artTitle && form) {
                const artInput = form.querySelector('input[name="artworks_selected"]');
                if (artInput) {
                    artInput.value = `«${artTitle}»`;
                }
            }
            modal.classList.add('active');
            document.body.classList.add('drawer-open');
        });
    });

    // Close button
    const closeBtn = modal.querySelector('.modal-close');
    if (closeBtn) {
        closeBtn.addEventListener('click', () => {
            modal.classList.remove('active');
            document.body.classList.remove('drawer-open');
        });
    }

    modal.addEventListener('click', (e) => {
        if (e.target === modal) {
            modal.classList.remove('active');
            document.body.classList.remove('drawer-open');
        }
    });

    // Form submit
    if (form) {
        form.addEventListener('submit', async (e) => {
            e.preventDefault();
            const submitBtn = form.querySelector('button[type="submit"]');
            const origText = submitBtn.textContent;
            submitBtn.disabled = true;
            submitBtn.textContent = 'Отправка заявки...';

            const consents = collectConsentFlags(form);
            if (!consents.pd_consent) {
                showToast('Пожалуйста, подтвердите согласие на обработку персональных данных', false);
                submitBtn.disabled = false;
                submitBtn.textContent = origText;
                return;
            }
            const csrfToken = document.querySelector('meta[name="csrf-token"]')?.getAttribute('content');
            const formData = new FormData(form);
            const payload = Object.assign(Object.fromEntries(formData.entries()), consents);

            try {
                const res = await fetch('/api/art-fitting/', {
                    method: 'POST',
                    headers: {
                        'Content-Type': 'application/json',
                        'X-CSRFToken': csrfToken || ''
                    },
                    body: JSON.stringify(payload)
                });
                const data = await res.json();
                if (data.success) {
                    window.triggerGoal('lead_art_fitting');
                    const tgDraft = formatLeadDraftForTelegram('Здравствуйте! Заявка на бесплатную примерку картин с сайта ЭКИПАЖ.', [
                        ['Имя', payload.name],
                        ['Телефон', payload.phone],
                        ['Адрес', payload.address],
                        ['Картины', payload.artworks_selected],
                        ['Комментарий', payload.message],
                    ]);
                    showToast(data.message || 'Заявка на примерку принята!');
                    form.reset();
                    if (fittingSuccessPanel) {
                        renderTelegramHandoffPanel(fittingSuccessPanel, {
                            formEl: form,
                            heading: 'Заявка на примерку сохранена',
                            subtitle: 'Нажмите кнопку ниже — откроется чат в Telegram с готовым текстом вашей заявки.',
                            telegramText: tgDraft,
                            onDone: () => {
                                modal.classList.remove('active');
                                document.body.classList.remove('drawer-open');
                            },
                        });
                    } else {
                        modal.classList.remove('active');
                        document.body.classList.remove('drawer-open');
                    }
                } else {
                    showToast(data.error || 'Ошибка отправки', false);
                }
            } catch (err) {
                showToast('Ошибка соединения с сервером', false);
            } finally {
                submitBtn.disabled = false;
                submitBtn.textContent = origText;
            }
        });
    }
}

// 9. Floating Quick Contact Assistant
function initFloatingQuickContact() {
    const toggleBtn = document.getElementById('floatingToggleBtn');
    const menu = document.getElementById('floatingContactMenu');

    if (!toggleBtn || !menu) return;

    toggleBtn.addEventListener('click', (e) => {
        e.stopPropagation();
        menu.classList.toggle('open');
    });

    document.addEventListener('click', (e) => {
        if (!menu.contains(e.target) && e.target !== toggleBtn) {
            menu.classList.remove('open');
        }
    });

    menu.querySelectorAll('.contact-bubble-item').forEach(item => {
        item.addEventListener('click', () => {
            menu.classList.remove('open');
        });
    });
}

// 10. Atelier Video Reel Playlist & Modal (Up to 10 rotating workshop clips)
function initVideoReelModal() {
    const playBtn = document.getElementById('btnPlayProcessVideo');
    const modal = document.getElementById('videoModal');
    const dataEl = document.getElementById('workshopVideosData');
    const previewVideo = document.getElementById('processPreviewVideo');
    const previewCounter = document.getElementById('processVideoCounter');
    const previewTitle = document.getElementById('processVideoBadgeText');
    const mediaCol = document.querySelector('.process-media-col');

    let videos = [];
    if (dataEl) {
        try {
            videos = JSON.parse(dataEl.textContent.trim()) || [];
        } catch (e) {
            videos = [];
        }
    }

    let currentIdx = 0;
    if (videos.length > 1) {
        try {
            const prevStored = parseInt(sessionStorage.getItem('gb_workshop_video_idx') || '-1', 10);
            currentIdx = Number.isNaN(prevStored) ? 0 : (prevStored + 1) % videos.length;
            sessionStorage.setItem('gb_workshop_video_idx', String(currentIdx));
        } catch (e) {
            currentIdx = 0;
        }
    }

    const defaultBadgeText = previewTitle ? previewTitle.textContent.trim() : 'Мастерская Equipage Studio';
    function sanitizeVideoTitle(raw) {
        const t = (raw || '').trim();
        if (!t) return defaultBadgeText;
        if (/^(?:(?:vid|img|mov|pxl|dcim|dsc|mvi|video|clip|screen|recording|rpreplay|whatsapp[\s_\-]*video|telegram[\s_\-]*video)[\s_\-]*\d[\d\s_\-]*|[\d\s_\-\.]{5,}|[0-9a-f]{8,})(?:\s*\(\d+\))?$/i.test(t)) {
            return defaultBadgeText;
        }
        return t;
    }

    function updatePreviewClip(idx) {
        if (!videos.length) return;
        currentIdx = ((idx % videos.length) + videos.length) % videos.length;
        const vid = videos[currentIdx];
        const safeTitle = sanitizeVideoTitle(vid.title);

        if (previewCounter) {
            if (videos.length > 1) {
                previewCounter.textContent = `${currentIdx + 1} / ${videos.length}`;
                previewCounter.classList.add('visible');
            } else {
                previewCounter.classList.remove('visible');
            }
        }
        if (previewTitle) {
            previewTitle.textContent = safeTitle;
        }
        if (mediaCol && vid.poster && isSafeMediaUrl(vid.poster)) {
            mediaCol.style.backgroundImage = `url("${vid.poster.replace(/"/g, '%22')}")`;
        }
        if (previewVideo) {
            if (vid.is_direct && vid.src && isSafeMediaUrl(vid.src)) {
                previewVideo.src = vid.src;
                previewVideo.poster = isSafeMediaUrl(vid.poster) ? vid.poster : '';
                previewVideo.loop = videos.length === 1;
                previewVideo.classList.add('active');
                const playPromise = previewVideo.play();
                if (playPromise && typeof playPromise.catch === 'function') {
                    playPromise.catch(() => {});
                }
            } else {
                previewVideo.pause();
                previewVideo.removeAttribute('src');
                previewVideo.classList.remove('active');
            }
        }
    }

    if (previewVideo) {
        previewVideo.addEventListener('ended', () => {
            if (videos.length > 1) {
                updatePreviewClip(currentIdx + 1);
            }
        });
    }

    if (videos.length) {
        updatePreviewClip(currentIdx);
    }

    if (!playBtn || !modal) return;

    const closeBtn = modal.querySelector('.modal-close');
    const iframe = document.getElementById('videoIframe');
    const nativePlayer = document.getElementById('videoNativePlayer');
    const emptyState = document.getElementById('videoEmptyState');
    const modalTitle = document.getElementById('videoModalTitle');
    const playlistBar = document.getElementById('videoPlaylistBar');
    const modalCounter = document.getElementById('videoModalCounter');
    const pillsWrap = document.getElementById('videoPlaylistPills');
    const prevClipBtn = document.getElementById('videoPrevClipBtn');
    const nextClipBtn = document.getElementById('videoNextClipBtn');

    function renderModalClip(idx) {
        if (!videos.length) {
            if (nativePlayer) {
                nativePlayer.pause();
                nativePlayer.removeAttribute('src');
                nativePlayer.style.display = 'none';
            }
            if (iframe) {
                iframe.src = '';
                iframe.style.display = 'none';
            }
            if (emptyState) emptyState.style.display = 'flex';
            if (playlistBar) playlistBar.classList.remove('visible');
            if (modalTitle) modalTitle.textContent = 'Видеоматериалы мастерской готовятся к публикации';
            return;
        }

        currentIdx = ((idx % videos.length) + videos.length) % videos.length;
        const vid = videos[currentIdx];
        if (emptyState) emptyState.style.display = 'none';
        if (modalTitle) modalTitle.textContent = sanitizeVideoTitle(vid.title);

        if (vid.is_direct) {
            if (iframe) {
                iframe.src = '';
                iframe.style.display = 'none';
            }
            if (nativePlayer && isSafeMediaUrl(vid.src)) {
                nativePlayer.style.display = 'block';
                nativePlayer.src = vid.src;
                nativePlayer.poster = isSafeMediaUrl(vid.poster) ? vid.poster : '';
                nativePlayer.loop = videos.length === 1;
                const p = nativePlayer.play();
                if (p && typeof p.catch === 'function') p.catch(() => {});
            }
        } else {
            if (nativePlayer) {
                nativePlayer.pause();
                nativePlayer.removeAttribute('src');
                nativePlayer.style.display = 'none';
            }
            if (iframe && isSafeMediaUrl(vid.src)) {
                iframe.style.display = 'block';
                iframe.src = vid.src;
            }
        }

        if (playlistBar) {
            if (videos.length > 1) {
                playlistBar.classList.add('visible');
                if (modalCounter) modalCounter.textContent = `Ролик ${currentIdx + 1} / ${videos.length}`;
                if (pillsWrap) {
                    pillsWrap.innerHTML = '';
                    videos.forEach((item, i) => {
                        const pill = document.createElement('button');
                        pill.type = 'button';
                        pill.className = 'video-playlist-pill' + (i === currentIdx ? ' active' : '');
                        pill.textContent = String(i + 1);
                        pill.title = sanitizeVideoTitle(item.title);
                        pill.addEventListener('click', () => renderModalClip(i));
                        pillsWrap.appendChild(pill);
                    });
                }
            } else {
                playlistBar.classList.remove('visible');
            }
        }
    }

    if (nativePlayer) {
        nativePlayer.addEventListener('ended', () => {
            if (videos.length > 1) {
                renderModalClip(currentIdx + 1);
            }
        });
    }

    if (prevClipBtn) {
        prevClipBtn.addEventListener('click', () => renderModalClip(currentIdx - 1));
    }
    if (nextClipBtn) {
        nextClipBtn.addEventListener('click', () => renderModalClip(currentIdx + 1));
    }

    playBtn.addEventListener('click', (e) => {
        e.preventDefault();
        if (previewVideo) previewVideo.pause();
        modal.classList.add('active');
        document.body.classList.add('drawer-open');
        renderModalClip(currentIdx);
    });

    function closeVideo() {
        modal.classList.remove('active');
        document.body.classList.remove('drawer-open');
        if (iframe) iframe.src = '';
        if (nativePlayer) {
            nativePlayer.pause();
            nativePlayer.removeAttribute('src');
        }
        if (videos.length) {
            updatePreviewClip(currentIdx);
        }
    }

    if (closeBtn) closeBtn.addEventListener('click', closeVideo);
    modal.addEventListener('click', (e) => {
        if (e.target === modal) closeVideo();
    });
}

// 11. General Contact Modal ("Связаться с нами")
function initGeneralContactModal() {
    const contactModal = document.getElementById('contactModal');
    if (!contactModal) return;

    const form = document.getElementById('generalContactForm');
    const tgBtn = document.getElementById('contactModalTelegramBtn');
    const successPanel = document.getElementById('contactModalTgSuccess');

    function syncContactModalTelegramHref() {
        if (!tgBtn) return;
        const nameVal = form?.querySelector('[name="name"]')?.value || '';
        const phoneVal = form?.querySelector('[name="phone"]')?.value || '';
        const interestVal = form?.querySelector('[name="interest"]')?.value || '';
        const messageVal = form?.querySelector('[name="message"]')?.value || '';
        const tgDraft = formatLeadDraftForTelegram('Здравствуйте! Пишу с сайта ЭКИПАЖ, хочу обсудить проект.', [
            ['Имя', nameVal],
            ['Телефон', phoneVal],
            ['Интересует', interestVal],
            ['Сообщение', messageVal],
        ]);
        tgBtn.href = buildTelegramPrefillUrl(tgDraft, tgBtn.getAttribute('data-base-href') || DEFAULT_TELEGRAM_DIRECT_URL);
    }

    document.querySelectorAll('.btn-open-contact').forEach(btn => {
        btn.addEventListener('click', (e) => {
            e.preventDefault();
            if (typeof window.closeMobileDrawer === 'function') {
                window.closeMobileDrawer();
            }
            resetTelegramHandoffState(successPanel, form);
            if (form) {
                const prefillInterest = btn.getAttribute('data-prefill-interest');
                const prefillMessage = btn.getAttribute('data-prefill-message');
                if (prefillInterest) {
                    const interestField = form.querySelector('[name="interest"]');
                    if (interestField) {
                        if (interestField.tagName === 'SELECT') {
                            const matched = Array.from(interestField.options).find(
                                opt => opt.value === prefillInterest || opt.textContent.trim() === prefillInterest
                            );
                            if (matched) interestField.value = matched.value;
                        } else {
                            interestField.value = prefillInterest;
                        }
                    }
                }
                if (prefillMessage) {
                    const msgField = form.querySelector('[name="message"]');
                    if (msgField) msgField.value = prefillMessage;
                }
            }
            syncContactModalTelegramHref();
            contactModal.classList.add('active');
            document.body.classList.add('drawer-open');
        });
    });

    contactModal.querySelectorAll('.btn-select-max').forEach(maxBtn => {
        maxBtn.addEventListener('click', () => {
            if (!form) return;
            const interestField = form.querySelector('[name="interest"]');
            const msgField = form.querySelector('[name="message"]');
            const phoneField = form.querySelector('[name="phone"]');
            if (interestField) interestField.value = 'Связь через мессенджер MAX';
            if (msgField && !msgField.value.trim()) {
                msgField.value = 'Прошу написать мне в мессенджер MAX по указанному номеру.';
            }
            syncContactModalTelegramHref();
            if (phoneField) phoneField.focus();
            showToast('Укажите телефон ниже — мы напишем вам в MAX.', true);
        });
    });

    if (!form) return;

    ['input', 'change'].forEach(evtName => {
        form.addEventListener(evtName, syncContactModalTelegramHref);
    });
    syncContactModalTelegramHref();

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        const submitBtn = form.querySelector('button[type="submit"]');
        const origText = submitBtn.textContent;
        submitBtn.disabled = true;
        submitBtn.textContent = 'Отправка...';

        const formData = new FormData(form);
        const consents = collectConsentFlags(form);
        if (!consents.pd_consent) {
            showToast('Пожалуйста, подтвердите согласие на обработку персональных данных', false);
            submitBtn.disabled = false;
            submitBtn.textContent = origText;
            return;
        }
        const name = formData.get('name');
        const phone = formData.get('phone');
        const interest = formData.get('interest') || '';
        const message = formData.get('message') || '';
        const website_check = formData.get('website_check') || '';

        const payload = {
            name: name,
            phone: phone,
            object_type: interest,
            message: `Запрос с сайта (ЭКИПАЖ): ${interest}. ${message}`.trim(),
            source: 'contact_modal',
            website_check: website_check,
            pd_consent: consents.pd_consent,
            marketing_consent: consents.marketing_consent
        };

        const csrfToken = getCsrfToken();

        try {
            const resp = await fetch('/api/quiz-lead/', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json',
                    'X-CSRFToken': csrfToken
                },
                body: JSON.stringify(payload)
            });

            const data = await resp.json();
            if (data.success) {
                window.triggerGoal('lead_contact_modal');
                const tgDraft = formatLeadDraftForTelegram('Здравствуйте! Заявка с сайта ЭКИПАЖ.', [
                    ['Имя', name],
                    ['Телефон', phone],
                    ['Интересует', interest],
                    ['Сообщение', message],
                ]);
                showToast('Заявка сохранена на сайте! Вы можете сразу открыть Telegram.', true);
                form.reset();
                syncContactModalTelegramHref();
                if (successPanel) {
                    renderTelegramHandoffPanel(successPanel, {
                        formEl: form,
                        heading: 'Заявка сохранена на сайте',
                        subtitle: 'Нажмите кнопку ниже — откроется чат с Натальей в Telegram с уже набранным текстом. Останется только нажать «Отправить».',
                        telegramText: tgDraft,
                        baseUrl: tgBtn ? tgBtn.getAttribute('data-base-href') : DEFAULT_TELEGRAM_DIRECT_URL,
                        onDone: () => {
                            contactModal.classList.remove('active');
                            document.body.classList.remove('drawer-open');
                        },
                    });
                } else {
                    contactModal.classList.remove('active');
                    document.body.classList.remove('drawer-open');
                }
            } else {
                showToast(data.error || 'Ошибка при отправке. Пожалуйста, попробуйте еще раз.', false);
            }
        } catch (err) {
            showToast('Ошибка сети. Проверьте подключение.', false);
        } finally {
            submitBtn.disabled = false;
            submitBtn.textContent = origText;
        }
    });
}

// 13. Universal Phone Mask (+7 (XXX) XXX-XX-XX)
function initPhoneMask() {
    const phoneInputs = document.querySelectorAll('input[type="tel"], input[name="phone"]');

    function getInputNumbersValue(input) {
        return input.value.replace(/\D/g, '');
    }

    function onPhoneInput(e) {
        const input = e.target;
        let inputNumbersValue = getInputNumbersValue(input);
        const selectionStart = input.selectionStart;
        let formattedInputValue = '';

        if (!inputNumbersValue) {
            return input.value = '';
        }

        if (input.value.length !== selectionStart) {
            if (e.data && /\D/g.test(e.data)) {
                input.value = inputNumbersValue;
            }
            return;
        }

        if (['7', '8', '9'].indexOf(inputNumbersValue[0]) > -1) {
            if (inputNumbersValue[0] === '9') inputNumbersValue = '7' + inputNumbersValue;
            const firstSymbols = '+7';
            formattedInputValue = firstSymbols + ' ';

            if (inputNumbersValue.length > 1) {
                formattedInputValue += '(' + inputNumbersValue.substring(1, 4);
            }
            if (inputNumbersValue.length >= 5) {
                formattedInputValue += ') ' + inputNumbersValue.substring(4, 7);
            }
            if (inputNumbersValue.length >= 8) {
                formattedInputValue += '-' + inputNumbersValue.substring(7, 9);
            }
            if (inputNumbersValue.length >= 10) {
                formattedInputValue += '-' + inputNumbersValue.substring(9, 11);
            }
        } else {
            formattedInputValue = '+' + inputNumbersValue.substring(0, 16);
        }

        input.value = formattedInputValue;
    }

    function onPhoneKeyDown(e) {
        const input = e.target;
        if (e.keyCode === 8 && getInputNumbersValue(input).length === 1) {
            input.value = '';
        }
    }

    function onPhonePaste(e) {
        const input = e.target;
        const inputNumbersValue = getInputNumbersValue(input);
        const pasted = e.clipboardData || window.clipboardData;
        if (pasted) {
            const pastedText = pasted.getData('Text');
            if (/\D/g.test(pastedText)) {
                input.value = inputNumbersValue;
            }
        }
    }

    phoneInputs.forEach(input => {
        input.removeEventListener('input', onPhoneInput);
        input.removeEventListener('keydown', onPhoneKeyDown);
        input.removeEventListener('paste', onPhonePaste);

        input.addEventListener('input', onPhoneInput);
        input.addEventListener('keydown', onPhoneKeyDown);
        input.addEventListener('paste', onPhonePaste);
    });
}
window.initPhoneMask = initPhoneMask;

// 14. Restoration Showcase Slider Controller (Continuous Circular Carousel)
function initRestorationSlider() {
    const track = document.getElementById('restorationSliderTrack');
    if (!track) return;

    const prevBtn = document.getElementById('restSliderPrev');
    const nextBtn = document.getElementById('restSliderNext');
    const dotsContainer = document.getElementById('restSliderDots');
    const cards = track.querySelectorAll('.restoration-slide-card');
    if (!cards.length) return;

    function getStep() {
        const firstCard = cards[0];
        const computedGap = parseFloat(window.getComputedStyle(track).gap) || 0;
        return (firstCard.offsetWidth || track.clientWidth) + computedGap;
    }

    function goToSlide(idx) {
        if (idx < 0) idx = cards.length - 1;
        if (idx >= cards.length) idx = 0;
        const targetCard = cards[idx];
        if (!targetCard) return;
        const targetLeft = targetCard.offsetLeft - track.offsetLeft;
        track.scrollTo({ left: targetLeft, behavior: 'smooth' });
    }

    function scrollNext() {
        const step = getStep();
        const maxScroll = track.scrollWidth - track.clientWidth;
        if (track.scrollLeft >= maxScroll - 25) {
            // Reached the end -> smooth circular loop to start
            track.scrollTo({ left: 0, behavior: 'smooth' });
        } else {
            track.scrollBy({ left: step, behavior: 'smooth' });
        }
    }

    function scrollPrev() {
        const step = getStep();
        if (track.scrollLeft <= 25) {
            // At start -> smooth circular loop to end
            const maxScroll = track.scrollWidth - track.clientWidth;
            track.scrollTo({ left: maxScroll, behavior: 'smooth' });
        } else {
            track.scrollBy({ left: -step, behavior: 'smooth' });
        }
    }

    // Generate navigation dots for the batch
    if (dotsContainer) {
        dotsContainer.innerHTML = '';
        cards.forEach((_, idx) => {
            const dot = document.createElement('span');
            dot.className = 'restoration-slider-dot' + (idx === 0 ? ' active' : '');
            dot.setAttribute('aria-label', `Перейти к объекту ${idx + 1}`);
            dot.addEventListener('click', () => {
                goToSlide(idx);
                resetAutoScroll();
            });
            dotsContainer.appendChild(dot);
        });
    }

    function updateActiveDot() {
        if (!dotsContainer) return;
        const step = getStep();
        const scrollLeft = track.scrollLeft;
        const activeIdx = Math.min(Math.round(scrollLeft / step), cards.length - 1);
        const dots = dotsContainer.querySelectorAll('.restoration-slider-dot');
        dots.forEach((dot, idx) => {
            dot.classList.toggle('active', idx === activeIdx);
        });
    }

    track.addEventListener('scroll', () => {
        window.requestAnimationFrame(updateActiveDot);
    }, { passive: true });

    if (prevBtn) {
        prevBtn.addEventListener('click', () => {
            scrollPrev();
            resetAutoScroll();
        });
    }

    if (nextBtn) {
        nextBtn.addEventListener('click', () => {
            scrollNext();
            resetAutoScroll();
        });
    }

    function resetAutoScroll() {}
}
window.initRestorationSlider = initRestorationSlider;

/**
 * Shared lightbox photo gallery controller for project and artwork detail modals.
 */
window.renderModalPhotoGallery = function(els, photos, activeIdx, fallbackTitle, onSelectPhoto) {
    const list = (Array.isArray(photos) && photos.length) ? photos : [];
    const safeIdx = list.length ? ((activeIdx % list.length) + list.length) % list.length : 0;
    const current = list[safeIdx] || { url: '', caption: '' };
    const hasMulti = list.length > 1;

    if (els.imgEl) {
        els.imgEl.src = isSafeMediaUrl(current.url) ? current.url : '';
        els.imgEl.alt = current.caption || fallbackTitle || '';
    }

    if (els.captionWrap && els.captionText) {
        if (current.caption) {
            els.captionText.textContent = current.caption;
            els.captionWrap.style.display = 'block';
        } else {
            els.captionWrap.style.display = 'none';
        }
    }

    if (els.prevBtn) els.prevBtn.style.display = hasMulti ? 'flex' : 'none';
    if (els.nextBtn) els.nextBtn.style.display = hasMulti ? 'flex' : 'none';

    if (els.counterEl) {
        if (hasMulti) {
            els.counterEl.textContent = `${safeIdx + 1} / ${list.length}`;
            els.counterEl.style.display = 'block';
        } else {
            els.counterEl.style.display = 'none';
        }
    }

    if (els.thumbsEl) {
        els.thumbsEl.innerHTML = '';
        if (hasMulti) {
            els.thumbsEl.classList.add('visible');
            list.forEach((photo, idx) => {
                const btn = document.createElement('button');
                btn.type = 'button';
                btn.className = 'modal-thumb-btn' + (idx === safeIdx ? ' active' : '');
                btn.setAttribute('aria-label', photo.caption || `Фото ${idx + 1}`);
                const img = document.createElement('img');
                img.src = isSafeMediaUrl(photo.url) ? photo.url : '';
                img.alt = photo.caption || `${fallbackTitle || ''} — ${idx + 1}`;
                btn.appendChild(img);
                btn.addEventListener('click', (e) => {
                    e.stopPropagation();
                    onSelectPhoto(idx);
                });
                els.thumbsEl.appendChild(btn);
            });
            const activeThumb = els.thumbsEl.querySelector('.modal-thumb-btn.active');
            if (activeThumb && typeof activeThumb.scrollIntoView === 'function') {
                activeThumb.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
            }
        } else {
            els.thumbsEl.classList.remove('visible');
        }
    }

    return safeIdx;
};

/**
 * Renders bottom thumbnail strip for sibling items in a category or showcase modal.
 */
window.renderModalSiblingStrip = function(opts) {
    const { wrapEl, labelEl, stripEl, labelText, entries, activeItemIdx, onSelect } = opts || {};
    if (!wrapEl || !stripEl) return;

    stripEl.innerHTML = '';
    if (!Array.isArray(entries) || entries.length <= 1) {
        wrapEl.classList.remove('visible');
        return;
    }

    if (labelEl) labelEl.textContent = labelText || '';
    wrapEl.classList.add('visible');

    entries.forEach(entry => {
        const item = entry.item || entry;
        const targetIdx = typeof entry.index === 'number' ? entry.index : 0;
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'modal-thumb-btn' + (targetIdx === activeItemIdx ? ' active' : '');
        btn.title = item.title || '';
        btn.setAttribute('aria-label', item.title || `Позиция ${targetIdx + 1}`);
        const img = document.createElement('img');
        const safeThumbUrl = item.image || (item.photos && item.photos[0] && item.photos[0].url) || '';
        img.src = isSafeMediaUrl(safeThumbUrl) ? safeThumbUrl : '';
        img.alt = item.title || '';
        btn.appendChild(img);
        btn.addEventListener('click', (e) => {
            e.stopPropagation();
            if (typeof onSelect === 'function') onSelect(targetIdx, item);
        });
        stripEl.appendChild(btn);
    });

    const activeBtn = stripEl.querySelector('.modal-thumb-btn.active');
    if (activeBtn && typeof activeBtn.scrollIntoView === 'function') {
        activeBtn.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' });
    }
};

/**
 * Shared 3s auto-slideshow + 2/3 lightbox modal controller for /projects/ and /materials/.
 */
window.initUnifiedShowcaseModal = function(cfg) {
    const jsonEl = document.getElementById(cfg.dataId);
    if (!jsonEl) return;

    let items = [];
    try {
        items = JSON.parse(jsonEl.textContent.trim()) || [];
    } catch (e) {
        console.error('Failed to parse showcase dataset', e);
        return;
    }
    if (!items.length) return;

    const el = (id) => (id ? document.getElementById(id) : null);
    const showcaseImg = el(cfg.showcaseImgId);
    const showcaseCounter = el(cfg.showcaseCounterId);
    const showcaseCategory = el(cfg.showcaseCategoryId);
    const showcaseTitle = el(cfg.showcaseTitleId);
    const showcaseDesc = el(cfg.showcaseDescId);
    const showcaseMeta = el(cfg.showcaseMetaId);
    const showcaseLink = el(cfg.showcaseLinkId);
    const showcasePrevBtn = el(cfg.showcasePrevBtnId);
    const showcaseNextBtn = el(cfg.showcaseNextBtnId);
    const showcaseFrame = el(cfg.showcaseFrameId);
    const showcaseOpenModalBtn = el(cfg.showcaseOpenModalBtnId);
    const expandHintBadge = el(cfg.expandHintBadgeId);

    const modal = el(cfg.modalId);
    const modalCloseBtn = el(cfg.modalCloseBtnId);
    const modalImg = el(cfg.modalImgId);
    const modalCounter = el(cfg.modalCounterId);
    const modalPrevBtn = el(cfg.modalPrevBtnId);
    const modalNextBtn = el(cfg.modalNextBtnId);
    const modalThumbs = el(cfg.modalThumbsId);
    const modalPhotoCaption = el(cfg.modalPhotoCaptionId);
    const modalPhotoCaptionText = el(cfg.modalPhotoCaptionTextId);
    const modalItemSwitcher = el(cfg.modalItemSwitcherId);
    const modalItemIdx = el(cfg.modalItemIdxId);
    const modalSwitchPrevBtn = el(cfg.modalSwitchPrevBtnId);
    const modalSwitchNextBtn = el(cfg.modalSwitchNextBtnId);
    const modalCategoryWrap = el(cfg.modalCategoryWrapId);
    const modalCategoryLabel = el(cfg.modalCategoryLabelId);
    const modalCategoryThumbs = el(cfg.modalCategoryThumbsId);

    function getPhotos(item) {
        if (item && Array.isArray(item.photos) && item.photos.length) return item.photos;
        return item && item.image ? [{ url: item.image, caption: '' }] : [];
    }

    const showcaseSlides = [];
    items.forEach((item, itemIdx) => {
        if (cfg.cycleAllPhotos) {
            const phList = getPhotos(item);
            if (phList.length) {
                phList.forEach((ph, phIdx) => {
                    showcaseSlides.push({
                        itemIndex: itemIdx,
                        photoIndex: phIdx,
                        url: ph.url || item.image || '',
                        caption: ph.caption || '',
                        item,
                    });
                });
                return;
            }
        }
        showcaseSlides.push({
            itemIndex: itemIdx,
            photoIndex: 0,
            url: item.image || '',
            caption: '',
            item,
        });
    });

    let currentSlideIndex = 0;
    let activeModalIndex = 0;
    let activePhotoIndex = 0;
    let autoSlideTimer = null;
    const autoSlideMs = Number(cfg.autoSlideMs) || 0;

    function lockShowcaseMetaRowHeight() {
        if (!showcaseMeta || typeof cfg.formatShowcaseMeta !== 'function') return;
        const metaRow = showcaseMeta.parentElement;
        if (!metaRow) return;
        metaRow.style.minHeight = '';

        const actionsEl = metaRow.lastElementChild;
        const actionsW = (actionsEl && actionsEl !== showcaseMeta) ? actionsEl.getBoundingClientRect().width : 0;
        const availW = Math.max(180, Math.floor(metaRow.clientWidth - actionsW - 64));

        metaRow.style.position = metaRow.style.position || 'relative';
        const probe = showcaseMeta.cloneNode(true);
        probe.removeAttribute('id');
        probe.style.position = 'absolute';
        probe.style.visibility = 'hidden';
        probe.style.pointerEvents = 'none';
        probe.style.width = `${availW}px`;
        metaRow.appendChild(probe);

        let maxMetaH = 0;
        items.forEach((item) => {
            probe.textContent = cfg.formatShowcaseMeta(item);
            const h = Math.ceil(probe.getBoundingClientRect().height);
            if (h > maxMetaH) maxMetaH = h;
        });
        metaRow.removeChild(probe);
        if (maxMetaH > 0) {
            showcaseMeta.style.minHeight = `${maxMetaH}px`;
        }
    }

    lockShowcaseMetaRowHeight();
    if (document.fonts && document.fonts.ready) {
        document.fonts.ready.then(lockShowcaseMetaRowHeight);
    }
    let showcaseResizeTimer = null;
    window.addEventListener('resize', () => {
        clearTimeout(showcaseResizeTimer);
        showcaseResizeTimer = setTimeout(lockShowcaseMetaRowHeight, 120);
    });

    function updateShowcase(idx) {
        if (!showcaseSlides.length) return;
        currentSlideIndex = ((idx % showcaseSlides.length) + showcaseSlides.length) % showcaseSlides.length;
        const slide = showcaseSlides[currentSlideIndex];
        const item = slide.item;
        const photos = getPhotos(item);

        if (showcaseImg) {
            showcaseImg.style.opacity = '0.35';
            setTimeout(() => {
                showcaseImg.src = isSafeMediaUrl(slide.url) ? slide.url : '';
                showcaseImg.alt = slide.caption || item.title;
                showcaseImg.style.opacity = '1';
            }, 120);
        }
        if (showcaseCounter) showcaseCounter.textContent = `${currentSlideIndex + 1} / ${showcaseSlides.length}`;
        if (showcaseCategory) showcaseCategory.textContent = item.category_name || '';
        if (showcaseTitle) {
            const pageHeading = (showcaseFrame && showcaseFrame.getAttribute('data-page-heading') || '').trim().toLowerCase();
            const rawCaption = (slide.caption || '').trim();
            const rawItemTitle = (item.title || '').trim();
            let displayTitle = '';
            if (cfg.cycleAllPhotos) {
                if (rawCaption) {
                    displayTitle = rawCaption;
                } else if (items.length > 1 || (pageHeading && rawItemTitle.toLowerCase() !== pageHeading)) {
                    displayTitle = rawItemTitle;
                }
            } else {
                displayTitle = rawItemTitle;
            }
            showcaseTitle.textContent = displayTitle;
            const captionOverlay = document.getElementById('matShowcaseCaptionOverlay');
            const gradientOverlay = document.getElementById('matShowcaseGradient');
            if (captionOverlay) captionOverlay.style.display = displayTitle ? 'block' : 'none';
            if (gradientOverlay) gradientOverlay.style.display = displayTitle ? 'block' : 'none';
        }
        if (showcaseDesc && typeof cfg.formatShowcaseDesc === 'function') {
            showcaseDesc.textContent = cfg.formatShowcaseDesc(item);
        }
        if (showcaseMeta && typeof cfg.formatShowcaseMeta === 'function') {
            showcaseMeta.textContent = cfg.formatShowcaseMeta(item);
        }
        if (expandHintBadge) {
            expandHintBadge.textContent = photos.length > 1
                ? `Рассмотреть детально (${photos.length} фото)`
                : 'Рассмотреть детально';
        }
        if (showcaseLink && isSafeMediaUrl(item.url)) showcaseLink.href = item.url;
    }

    function stopAutoSlide() {
        if (autoSlideTimer) {
            clearInterval(autoSlideTimer);
            autoSlideTimer = null;
        }
    }

    function startAutoSlide() {
        stopAutoSlide();
        if (autoSlideMs > 0 && showcaseSlides.length > 1 && (!modal || modal.style.display !== 'flex')) {
            autoSlideTimer = setInterval(() => updateShowcase(currentSlideIndex + 1), autoSlideMs);
        }
    }

    if (showcasePrevBtn) {
        showcasePrevBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            updateShowcase(currentSlideIndex - 1);
            startAutoSlide();
        });
    }
    if (showcaseNextBtn) {
        showcaseNextBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            updateShowcase(currentSlideIndex + 1);
            startAutoSlide();
        });
    }
    if (showcaseFrame) {
        showcaseFrame.addEventListener('mouseenter', stopAutoSlide);
        showcaseFrame.addEventListener('mouseleave', startAutoSlide);
        showcaseFrame.addEventListener('touchstart', stopAutoSlide, { passive: true });
        showcaseFrame.addEventListener('touchend', () => setTimeout(startAutoSlide, 2000), { passive: true });
        showcaseFrame.addEventListener('click', (e) => {
            if (e.target.closest('.slide-nav-btn')) return;
            const slide = showcaseSlides[currentSlideIndex] || { itemIndex: 0, photoIndex: 0 };
            openModal(slide.itemIndex, slide.photoIndex);
        });
    }
    if (showcaseOpenModalBtn) {
        showcaseOpenModalBtn.addEventListener('click', () => {
            const slide = showcaseSlides[currentSlideIndex] || { itemIndex: 0, photoIndex: 0 };
            openModal(slide.itemIndex, slide.photoIndex);
        });
    }

    startAutoSlide();

    function renderModalPhotos() {
        const item = items[activeModalIndex];
        const photos = getPhotos(item);
        if (typeof window.renderModalPhotoGallery === 'function') {
            activePhotoIndex = window.renderModalPhotoGallery(
                {
                    imgEl: modalImg,
                    captionWrap: modalPhotoCaption,
                    captionText: modalPhotoCaptionText,
                    counterEl: modalCounter,
                    prevBtn: modalPrevBtn,
                    nextBtn: modalNextBtn,
                    thumbsEl: modalThumbs,
                },
                photos,
                activePhotoIndex,
                item.title,
                (selectedIdx) => {
                    activePhotoIndex = selectedIdx;
                    renderModalPhotos();
                }
            );
        }
    }

    function renderModal() {
        const item = items[activeModalIndex];
        renderModalPhotos();
        if (modalItemSwitcher && modalItemIdx) {
            if (items.length > 1) {
                modalItemSwitcher.classList.add('visible');
                modalItemIdx.textContent = `${cfg.itemLabel || 'Элемент'} ${activeModalIndex + 1} / ${items.length}`;
            } else {
                modalItemSwitcher.classList.remove('visible');
            }
        }
        if (modalCategoryWrap && modalCategoryThumbs && typeof window.renderModalSiblingStrip === 'function') {
            const entries = (typeof cfg.getSiblingEntries === 'function')
                ? cfg.getSiblingEntries(item, items)
                : items.map((it, idx) => ({ item: it, index: idx }));
            const labelText = (typeof cfg.formatCategoryLabel === 'function')
                ? cfg.formatCategoryLabel(item, entries.length)
                : `Похожие и другие позиции (${entries.length})`;
            window.renderModalSiblingStrip({
                wrapEl: modalCategoryWrap,
                labelEl: modalCategoryLabel,
                stripEl: modalCategoryThumbs,
                labelText: labelText,
                entries: entries,
                activeItemIdx: activeModalIndex,
                onSelect: (targetIdx) => {
                    activeModalIndex = targetIdx;
                    activePhotoIndex = 0;
                    renderModal();
                },
            });
        }
        if (typeof cfg.renderModalDetails === 'function') {
            cfg.renderModalDetails(item);
        }
    }

    function openModal(index, initialPhotoIdx = 0) {
        stopAutoSlide();
        activeModalIndex = ((index % items.length) + items.length) % items.length;
        activePhotoIndex = Number(initialPhotoIdx) || 0;
        renderModal();
        if (modal) {
            modal.style.display = 'flex';
            document.body.style.overflow = 'hidden';
        }
    }

    function closeModal() {
        if (modal) modal.style.display = 'none';
        document.body.style.overflow = '';
        startAutoSlide();
    }

    if (cfg.openFromQuery && typeof URLSearchParams === 'function') {
        const params = new URLSearchParams(window.location.search);
        if (params.get('open') === '1') {
            const reqImg = params.get('img') || '';
            let targetSlideIdx = 0;
            if (reqImg && isSafeMediaUrl(reqImg)) {
                const matched = showcaseSlides.findIndex(s => s.url === reqImg);
                if (matched >= 0) targetSlideIdx = matched;
            }
            const slide = showcaseSlides[targetSlideIdx] || { itemIndex: 0, photoIndex: 0 };
            updateShowcase(targetSlideIdx);
            openModal(slide.itemIndex, slide.photoIndex);
        }
    }

    if (modalPrevBtn) modalPrevBtn.addEventListener('click', () => { activePhotoIndex -= 1; renderModalPhotos(); });
    if (modalNextBtn) modalNextBtn.addEventListener('click', () => { activePhotoIndex += 1; renderModalPhotos(); });
    if (modalSwitchPrevBtn) {
        modalSwitchPrevBtn.addEventListener('click', () => {
            activeModalIndex = (activeModalIndex - 1 + items.length) % items.length;
            activePhotoIndex = 0;
            renderModal();
        });
    }
    if (modalSwitchNextBtn) {
        modalSwitchNextBtn.addEventListener('click', () => {
            activeModalIndex = (activeModalIndex + 1) % items.length;
            activePhotoIndex = 0;
            renderModal();
        });
    }
    if (modalCloseBtn) modalCloseBtn.addEventListener('click', closeModal);
    if (modal) {
        modal.addEventListener('click', (e) => {
            if (e.target === modal) closeModal();
        });
    }
    document.addEventListener('keydown', (e) => {
        if (!modal || modal.style.display !== 'flex') return;
        if (e.key === 'Escape') closeModal();
        else if (e.key === 'ArrowLeft') { activePhotoIndex -= 1; renderModalPhotos(); }
        else if (e.key === 'ArrowRight') { activePhotoIndex += 1; renderModalPhotos(); }
    });
};

// 16. About Us Photo Window Switcher
function initAboutPhotoWindow() {
    const dataEl = document.getElementById('aboutPhotosData');
    const imgEl = document.getElementById('aboutPhotoImg');
    if (!dataEl || !imgEl) return;

    let photos = [];
    try {
        photos = JSON.parse(dataEl.textContent.trim()) || [];
    } catch (e) {
        photos = [];
    }
    if (photos.length <= 1) return;

    const prevBtn = document.getElementById('aboutPhotoPrev');
    const nextBtn = document.getElementById('aboutPhotoNext');
    const counterEl = document.getElementById('aboutPhotoCounter');
    const captionEl = document.getElementById('aboutPhotoCaption');
    let idx = 0;

    function renderAboutPhoto(nextIdx) {
        idx = ((nextIdx % photos.length) + photos.length) % photos.length;
        const item = photos[idx];
        imgEl.style.opacity = '0.35';
        setTimeout(() => {
            imgEl.src = isSafeMediaUrl(item.url) ? item.url : '';
            imgEl.style.opacity = '1';
        }, 120);
        if (counterEl) counterEl.textContent = `${idx + 1} / ${photos.length}`;
        if (captionEl) {
            if (item.caption) {
                captionEl.textContent = item.caption;
                captionEl.style.display = 'block';
            } else {
                captionEl.style.display = 'none';
            }
        }
    }

    if (prevBtn) prevBtn.addEventListener('click', () => renderAboutPhoto(idx - 1));
    if (nextBtn) nextBtn.addEventListener('click', () => renderAboutPhoto(idx + 1));
}

// 17. Cookie & Analytics Notice Banner (152-FZ)
function initCookieConsentBanner() {
    const banner = document.getElementById('cookieConsentBanner');
    if (!banner) return;

    let savedChoice = null;
    try {
        savedChoice = localStorage.getItem('eq_cookie_consent');
    } catch (e) {
        savedChoice = null;
    }

    if (!savedChoice) {
        banner.classList.add('visible');
    }

    const acceptBtn = document.getElementById('cookieAcceptAll');
    const essentialBtn = document.getElementById('cookieAcceptEssential');

    function applyChoice(mode) {
        try {
            localStorage.setItem('eq_cookie_consent', mode);
        } catch (e) {}
        banner.classList.remove('visible');
        if (mode === 'all' && typeof window.__initYandexMetrika === 'function') {
            window.__initYandexMetrika();
        }
    }

    if (acceptBtn) acceptBtn.addEventListener('click', () => applyChoice('all'));
    if (essentialBtn) essentialBtn.addEventListener('click', () => applyChoice('essential'));
}

// 18. Fullscreen Photo Zoom & Pan Lightbox
function initPhotoZoomLightbox() {
    let overlay = document.getElementById('photoZoomOverlay');
    let zoomImg = null;
    let captionEl = null;
    let toggleBtn = null;
    let closeBtn = null;
    let stageEl = null;

    let isZoomed = false;
    let panX = 0;
    let panY = 0;
    let isDragging = false;
    let dragStartX = 0;
    let dragStartY = 0;
    let dragBaseX = 0;
    let dragBaseY = 0;
    let pointerMoved = false;
    const ZOOM_SCALE = 2.2;

    function buildOverlay() {
        if (overlay) return;
        overlay = document.createElement('div');
        overlay.id = 'photoZoomOverlay';
        overlay.className = 'photo-zoom-overlay';
        overlay.setAttribute('role', 'dialog');
        overlay.setAttribute('aria-modal', 'true');
        overlay.setAttribute('aria-label', 'Детальный просмотр фотографии');

        const toolbar = document.createElement('div');
        toolbar.className = 'photo-zoom-toolbar';

        captionEl = document.createElement('div');
        captionEl.className = 'photo-zoom-caption';

        const controls = document.createElement('div');
        controls.className = 'photo-zoom-controls';

        toggleBtn = document.createElement('button');
        toggleBtn.type = 'button';
        toggleBtn.className = 'photo-zoom-btn';
        toggleBtn.textContent = 'Увеличить';

        closeBtn = document.createElement('button');
        closeBtn.type = 'button';
        closeBtn.className = 'photo-zoom-close';
        closeBtn.setAttribute('aria-label', 'Закрыть детальный просмотр');
        closeBtn.textContent = '×';

        controls.appendChild(toggleBtn);
        controls.appendChild(closeBtn);
        toolbar.appendChild(captionEl);
        toolbar.appendChild(controls);

        stageEl = document.createElement('div');
        stageEl.className = 'photo-zoom-stage';

        zoomImg = document.createElement('img');
        zoomImg.className = 'photo-zoom-img';
        zoomImg.alt = '';
        zoomImg.draggable = false;
        stageEl.appendChild(zoomImg);

        const hintEl = document.createElement('div');
        hintEl.className = 'photo-zoom-hint';
        hintEl.textContent = 'Нажмите на фото для приближения или перетаскивайте мышью • Esc — закрыть';

        overlay.appendChild(toolbar);
        overlay.appendChild(stageEl);
        overlay.appendChild(hintEl);
        document.body.appendChild(overlay);

        toggleBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            setZoomState(!isZoomed);
        });

        closeBtn.addEventListener('click', (e) => {
            e.stopPropagation();
            closeOverlay();
        });

        overlay.addEventListener('click', (e) => {
            if (e.target === overlay || e.target === stageEl) {
                closeOverlay();
            }
        });

        zoomImg.addEventListener('pointerdown', (e) => {
            if (e.button !== undefined && e.button !== 0 && e.pointerType === 'mouse') return;
            pointerMoved = false;
            if (!isZoomed) return;
            isDragging = true;
            dragStartX = e.clientX;
            dragStartY = e.clientY;
            dragBaseX = panX;
            dragBaseY = panY;
            zoomImg.classList.add('dragging');
            if (zoomImg.setPointerCapture && e.pointerId !== undefined) {
                try { zoomImg.setPointerCapture(e.pointerId); } catch (err) {}
            }
        });

        zoomImg.addEventListener('pointermove', (e) => {
            if (!isDragging || !isZoomed) return;
            const dx = e.clientX - dragStartX;
            const dy = e.clientY - dragStartY;
            if (Math.hypot(dx, dy) > 5) {
                pointerMoved = true;
            }
            panX = clampPan(dragBaseX + dx, stageEl.clientWidth);
            panY = clampPan(dragBaseY + dy, stageEl.clientHeight);
            applyTransform();
        });

        function endDrag(e) {
            if (isDragging && zoomImg.releasePointerCapture && e.pointerId !== undefined) {
                try { zoomImg.releasePointerCapture(e.pointerId); } catch (err) {}
            }
            isDragging = false;
            zoomImg.classList.remove('dragging');
        }

        zoomImg.addEventListener('pointerup', endDrag);
        zoomImg.addEventListener('pointercancel', endDrag);

        zoomImg.addEventListener('click', (e) => {
            e.stopPropagation();
            if (pointerMoved) {
                pointerMoved = false;
                return;
            }
            if (!isZoomed) {
                const rect = zoomImg.getBoundingClientRect();
                const offsetX = rect.width ? (rect.left + rect.width / 2 - e.clientX) : 0;
                const offsetY = rect.height ? (rect.top + rect.height / 2 - e.clientY) : 0;
                panX = clampPan(offsetX * 0.9, stageEl.clientWidth);
                panY = clampPan(offsetY * 0.9, stageEl.clientHeight);
                setZoomState(true);
            } else {
                setZoomState(false);
            }
        });

        document.addEventListener('keydown', (e) => {
            if (!overlay || !overlay.classList.contains('active')) return;
            if (e.key === 'Escape') {
                e.preventDefault();
                e.stopImmediatePropagation();
                closeOverlay();
            }
        }, true);
    }

    function clampPan(val, viewportAxis) {
        const limit = Math.max(220, Math.round(viewportAxis * 0.72));
        return Math.max(-limit, Math.min(limit, val));
    }

    function applyTransform() {
        if (!zoomImg) return;
        if (isZoomed) {
            zoomImg.style.transform = `translate3d(${panX}px, ${panY}px, 0) scale(${ZOOM_SCALE})`;
            zoomImg.classList.add('zoomed');
            if (toggleBtn) toggleBtn.textContent = '1× Сбросить';
        } else {
            panX = 0;
            panY = 0;
            zoomImg.style.transform = 'translate3d(0, 0, 0) scale(1)';
            zoomImg.classList.remove('zoomed');
            if (toggleBtn) toggleBtn.textContent = 'Увеличить 2.2×';
        }
    }

    function setZoomState(nextZoomed) {
        isZoomed = !!nextZoomed;
        if (!isZoomed) {
            panX = 0;
            panY = 0;
        }
        applyTransform();
    }

    function openOverlay(src, title) {
        if (!src || !isSafeMediaUrl(src)) return;
        buildOverlay();
        zoomImg.src = src;
        zoomImg.alt = title || '';
        captionEl.textContent = title || '';
        captionEl.style.display = title ? 'block' : 'none';
        setZoomState(false);
        overlay.classList.add('active');
        document.body.classList.add('drawer-open');
    }

    function closeOverlay() {
        if (!overlay) return;
        overlay.classList.remove('active');
        setZoomState(false);
        const anyModalOpen = Array.from(document.querySelectorAll('.modal-backdrop')).some(
            m => m.classList.contains('active') || getComputedStyle(m).display === 'flex'
        );
        if (!anyModalOpen) {
            document.body.classList.remove('drawer-open');
        }
    }

    function resolveCaption(targetImg) {
        if (!targetImg) return '';
        const container = targetImg.closest('.modal-media-stage, .about-photo-window, div');
        if (container) {
            const cap = container.querySelector(
                '#projectDetailPhotoCaption, #materialDetailPhotoCaption, #aboutPhotoCaption, #modalPhotoCaptionText, #matModalPhotoCaptionText, #artModalPhotoCaptionText'
            );
            if (cap && cap.textContent.trim() && getComputedStyle(cap).display !== 'none') {
                return cap.textContent.trim();
            }
        }
        return targetImg.getAttribute('alt') || '';
    }

    document.addEventListener('click', (e) => {
        const zoomBtn = e.target.closest('.media-zoom-btn[data-zoom-target]');
        if (zoomBtn) {
            e.preventDefault();
            e.stopPropagation();
            const targetImg = document.getElementById(zoomBtn.getAttribute('data-zoom-target'));
            if (targetImg) {
                openOverlay(targetImg.currentSrc || targetImg.getAttribute('src'), resolveCaption(targetImg));
            }
            return;
        }

        const imgTrigger = e.target.closest('img.zoomable-photo, .restoration-slide-img img');
        if (imgTrigger) {
            e.preventDefault();
            e.stopPropagation();
            openOverlay(imgTrigger.currentSrc || imgTrigger.getAttribute('src'), resolveCaption(imgTrigger));
        }
    });
}

// 19. Homepage Three-Direction Windows Auto-Slider (4 seconds per frame)
function initDirectionSliders() {
    const cards = document.querySelectorAll('.direction-window-item');
    if (!cards.length) return;

    cards.forEach((itemEl, cardIdx) => {
        const dataEl = itemEl.querySelector('.direction-photos-json');
        const cardLink = itemEl.querySelector('.direction-window-card');
        const imgWrap = itemEl.querySelector('.direction-window-img');
        const imgEl = imgWrap ? imgWrap.querySelector('img') : null;
        if (!dataEl || !imgWrap || !imgEl) return;

        let photos = [];
        try {
            photos = JSON.parse(dataEl.textContent.trim()) || [];
        } catch (e) {
            photos = [];
        }
        photos = photos.filter(ph => ph && ph.url && isSafeMediaUrl(ph.url));
        if (photos.length <= 1) return;

        const counterEl = itemEl.querySelector('.direction-slide-counter');
        const prevBtn = itemEl.querySelector('.direction-slide-nav.prev');
        const nextBtn = itemEl.querySelector('.direction-slide-nav.next');
        const baseHref = (cardLink && cardLink.getAttribute('data-base-href')) || (cardLink && cardLink.getAttribute('href')) || '/materials/';
        let idx = 0;
        let autoTimer = null;
        let startDelayTimer = null;

        function updateCardLink(photoUrl) {
            if (!cardLink) return;
            const sep = baseHref.indexOf('?') >= 0 ? '&' : '?';
            cardLink.setAttribute('href', `${baseHref}${sep}img=${encodeURIComponent(photoUrl)}`);
        }

        function showSlide(nextIdx) {
            idx = ((nextIdx % photos.length) + photos.length) % photos.length;
            const photo = photos[idx];
            imgEl.style.opacity = '0.35';
            setTimeout(() => {
                imgEl.src = photo.url;
                imgEl.alt = photo.caption || imgEl.alt;
                imgEl.style.opacity = '1';
            }, 120);
            if (counterEl) counterEl.textContent = `${idx + 1} / ${photos.length}`;
            updateCardLink(photo.url);
        }

        function stopAuto() {
            if (startDelayTimer) {
                clearTimeout(startDelayTimer);
                startDelayTimer = null;
            }
            if (autoTimer) {
                clearInterval(autoTimer);
                autoTimer = null;
            }
        }

        function startAuto(immediateOffset) {
            stopAuto();
            const beginLoop = () => {
                autoTimer = setInterval(() => showSlide(idx + 1), 4000);
            };
            if (immediateOffset) {
                startDelayTimer = setTimeout(() => {
                    showSlide(idx + 1);
                    beginLoop();
                }, immediateOffset);
            } else {
                beginLoop();
            }
        }

        if (prevBtn) {
            prevBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                showSlide(idx - 1);
                startAuto(0);
            });
        }
        if (nextBtn) {
            nextBtn.addEventListener('click', (e) => {
                e.preventDefault();
                e.stopPropagation();
                showSlide(idx + 1);
                startAuto(0);
            });
        }

        itemEl.addEventListener('mouseenter', stopAuto);
        itemEl.addEventListener('mouseleave', () => startAuto(0));
        itemEl.addEventListener('touchstart', stopAuto, { passive: true });
        itemEl.addEventListener('touchend', () => setTimeout(() => startAuto(0), 2500), { passive: true });

        updateCardLink(photos[0].url);
        startAuto(4000 + cardIdx * 900);
    });
}


