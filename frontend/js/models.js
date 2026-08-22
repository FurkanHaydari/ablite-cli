import { dom } from './dom.js';
import { t } from './i18n.js';

let downloadPollInterval = null;

export async function loadModels() {
    try {
        const res = await fetch('/api/models');
        if (!res.ok) return;
        const modelsData = await res.json();

        const confRes = await fetch('/api/config');
        const conf = await confRes.json();
        const activeModel = conf.model_repo_id;
        
        const completeModels = modelsData.filter(m => m.is_complete);
        const incompleteModels = modelsData.filter(m => !m.is_complete);
        
        if (dom.downloadedModelsList) {
            dom.downloadedModelsList.innerHTML = '';
            if (incompleteModels.length > 0) {
                incompleteModels.forEach(m => {
                    const mItem = document.createElement('div');
                    mItem.style = 'padding: 0.5rem; background: rgba(0,0,0,0.2); border: 1px solid var(--border-color); border-radius: 4px; display: flex; justify-content: space-between; align-items: center;';
                    
                    let leftContent = `
                        <div>
                            <div style="font-weight: 500; font-size: 0.85rem; color: var(--text-color);">${m.display_name}</div>
                            <div style="font-size: 0.75rem; color: var(--text-secondary);">${m.size_on_disk_str} • Partial Download</div>
                        </div>
                    `;
                    
                    let rightContent = `
                        <div style="display: flex; gap: 0.5rem;">
                            <button class="primary-btn small-btn resume-btn" data-repo="${m.repo_id}" title="Devam Et"><i class="fa-solid fa-play"></i></button>
                            <button class="danger-btn small-btn delete-btn" data-repo="${m.repo_id}" title="Sil"><i class="fa-solid fa-trash"></i></button>
                        </div>
                    `;
                    
                    mItem.innerHTML = leftContent + rightContent;
                    dom.downloadedModelsList.appendChild(mItem);
                });

                dom.downloadedModelsList.querySelectorAll('.resume-btn').forEach(btn => {
                    btn.addEventListener('click', (e) => {
                        const repo = e.currentTarget.getAttribute('data-repo');
                        if (dom.repoInput) dom.repoInput.value = repo;
                        if (dom.startDownloadBtn) dom.startDownloadBtn.click();
                    });
                });

                dom.downloadedModelsList.querySelectorAll('.delete-btn').forEach(btn => {
                    btn.addEventListener('click', async (e) => {
                        if(!confirm(t("confirm_delete_partial"))) return;
                        const repo = e.currentTarget.getAttribute('data-repo');
                        await fetch('/api/models/delete', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ repo_id: repo })
                        });
                        loadModels();
                    });
                });
            } else {
                dom.downloadedModelsList.innerHTML = `<div style="text-align: center; color: var(--text-secondary); font-size: 0.85rem; padding: 1rem;">${t("no_partial_downloads")}</div>`;
            }
        }
        
        if (dom.modelSelectionList) {
            dom.modelSelectionList.innerHTML = '';
            
            if (completeModels.length === 0) {
                dom.modelSelectionList.innerHTML = '<div class="model-list-empty">No downloaded model found. Please download a new model.</div>';
                if (dom.currentModelName) dom.currentModelName.textContent = "Download Model";
                return;
            }

            const grouped = {};
            completeModels.forEach(m => {
                if(!grouped[m.base_repo]) grouped[m.base_repo] = [];
                grouped[m.base_repo].push(m);
            });

            let activeModelFound = false;

            Object.keys(grouped).forEach(base_repo => {
                const groupDiv = document.createElement('div');
                groupDiv.className = 'model-group';
                
                const groupHeader = document.createElement('div');
                groupHeader.className = 'model-group-header';
                groupHeader.style.display = 'flex';
                groupHeader.style.justifyContent = 'space-between';
                groupHeader.style.alignItems = 'center';
                
                groupHeader.innerHTML = `
                    <div><i class="fa-solid fa-cube"></i> ${base_repo}</div>
                    <button class="danger-btn small-btn group-delete-btn" data-repo="${base_repo}" title="Delete Repository" style="padding: 2px 8px; font-size: 0.8rem; background: transparent; color: var(--danger-color); border: 1px solid var(--danger-color); border-radius: 4px; cursor: pointer; transition: all 0.2s;"><i class="fa-solid fa-trash"></i></button>
                `;
                groupDiv.appendChild(groupHeader);
                
                // Add hover effect for the button
                const deleteBtn = groupHeader.querySelector('.group-delete-btn');
                if (deleteBtn) {
                    deleteBtn.addEventListener('mouseenter', () => {
                        deleteBtn.style.background = 'rgba(255, 59, 48, 0.1)';
                    });
                    deleteBtn.addEventListener('mouseleave', () => {
                        deleteBtn.style.background = 'transparent';
                    });
                    
                    deleteBtn.addEventListener('click', async (e) => {
                        e.stopPropagation();
                        if (!confirm(t('confirm_delete_repo') || "Are you sure you want to completely delete this model repository from your disk?")) return;
                        
                        deleteBtn.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i>';
                        try {
                            const res = await fetch('/api/models/delete', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ repo_id: base_repo })
                            });
                            if (res.ok) {
                                loadModels(); // Reload list
                            }
                        } catch (err) {
                            console.error("Failed to delete model", err);
                            deleteBtn.innerHTML = '<i class="fa-solid fa-trash"></i>';
                        }
                    });
                }
                
                const variantList = document.createElement('div');
                
                grouped[base_repo].forEach(m => {
                    const vItem = document.createElement('div');
                    const isSelected = m.repo_id === activeModel;
                    if (isSelected && !m.exceeds_ram) {
                        activeModelFound = true;
                        if (dom.currentModelName) dom.currentModelName.textContent = m.display_name;
                    }
                    
                    vItem.className = 'variant-item';
                    if (isSelected && !m.exceeds_ram) vItem.classList.add('selected');
                    if (m.exceeds_ram) vItem.classList.add('disabled');
                    
                    let leftContent = `
                        <div class="variant-info-col">
                            <div class="variant-info-row">
                                <span class="variant-name ${m.exceeds_ram ? 'disabled' : ''}">${m.display_name.split(' (')[1] ? m.display_name.split(' (')[1].replace(')','') : m.display_name}</span>
                                <span class="variant-size">${m.size_on_disk_str}</span>
                            </div>
                            <div class="variant-vibe">${m.vibe ? (t(m.vibe) || m.vibe) : ''}</div>
                        </div>
                    `;
                    
                    let rightContent = '';
                    if (m.exceeds_ram) {
                        rightContent = `<div class="variant-status-error"><i class="fa-solid fa-triangle-exclamation"></i> ${t('insufficient_ram') || 'RAM Yetersiz'}</div>`;
                    } else if (isSelected) {
                        rightContent = `<div class="variant-status-active"><i class="fa-solid fa-circle-check"></i> ${t('status_active') || 'Aktif'}</div>`;
                    }
                    
                    vItem.innerHTML = leftContent + rightContent;
                    
                    if (!m.exceeds_ram) {
                        vItem.addEventListener('click', async () => {
                            if (isSelected) return;
                            
                            if (dom.currentModelName) dom.currentModelName.innerHTML = `<i class="fa-solid fa-spinner fa-spin"></i> Loading...`;
                            if (dom.modelSelectModal) dom.modelSelectModal.classList.add('hidden');
                            
                            const repo_id = m.repo_id;
                            await fetch('/api/config/model', {
                                method: 'POST',
                                headers: { 'Content-Type': 'application/json' },
                                body: JSON.stringify({ repo_id: repo_id })
                            });
                            
                            // Unload current model so next run uses new config
                            await fetch('/api/model/unload', { method: 'POST', headers: { 'Content-Type': 'application/json' }});
                            loadModels();
                        });
                    }
                    
                    variantList.appendChild(vItem);
                });
                
                groupDiv.appendChild(variantList);
                dom.modelSelectionList.appendChild(groupDiv);
            });

            if (!activeModelFound && dom.currentModelName) {
                dom.currentModelName.textContent = "No Model Selected";
            }
        }
    } catch (e) {
        console.error("Error loading models", e);
    }
}
