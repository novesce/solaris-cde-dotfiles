chrome.runtime.onMessage.addListener((message, {tab, documentId}) => {
    if (message !== "apply-web-fonts" || tab?.id === undefined || !documentId) {
        return;
    }
    chrome.scripting.insertCSS({
        target: {tabId: tab.id, documentIds: [documentId]},
        files: ["web-fonts.css"],
        origin: "USER",
    }).catch(() => {
        // A frame can close or lose site access before the stylesheet is inserted.
    });
});
