chrome.runtime.sendMessage("apply-web-fonts").catch(() => {
    // The extension can be disabled while a page is opening.
});
