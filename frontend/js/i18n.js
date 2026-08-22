import { dom } from './dom.js';

export let translations = {};
export let currentLang = localStorage.getItem('ablite_lang') || 'tr';

export async function initTranslations() {
    try {
        const res = await fetch('/static/translations.json');
        translations = await res.json();
        updateTranslations();
    } catch (e) { console.error("Failed to load translations", e); }
}

export function updateTranslations() {
    if (!translations[currentLang]) return;
    const dict = translations[currentLang];

    document.querySelectorAll('[data-i18n]').forEach(el => {
        const key = el.getAttribute('data-i18n');
        if (dict[key]) el.innerHTML = dict[key];
    });

    document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
        const key = el.getAttribute('data-i18n-placeholder');
        if (dict[key]) el.setAttribute('placeholder', dict[key]);
    });

    if (dom.langText) {
        dom.langText.innerText = currentLang === 'tr' ? 'EN' : 'TR';
    }
}

export function t(key) {
    if (translations[currentLang] && translations[currentLang][key]) {
        return translations[currentLang][key];
    }
    return key;
}

export function toggleLanguage() {
    currentLang = currentLang === 'tr' ? 'en' : 'tr';
    localStorage.setItem('ablite_lang', currentLang);
    updateTranslations();
}
