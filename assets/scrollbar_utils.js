// Enhanced Scrollbar Utilities for MSC Clinical Trials Dashboard

// Smooth scroll utility function
function smoothScrollTo(targetPosition, duration = 500) {
    const startPosition = window.pageYOffset;
    const distance = targetPosition - startPosition;
    let startTime = null;

    function animation(currentTime) {
        if (startTime === null) startTime = currentTime;
        const timeElapsed = currentTime - startTime;
        const run = ease(timeElapsed, startPosition, distance, duration);
        window.scrollTo(0, run);
        if (timeElapsed < duration) requestAnimationFrame(animation);
    }

    function ease(t, b, c, d) {
        t /= d / 2;
        if (t < 1) return c / 2 * t * t + b;
        t--;
        return -c / 2 * (t * (t - 2) - 1) + b;
    }

    requestAnimationFrame(animation);
}

// Add scroll indicators for long content
function addScrollIndicators() {
    const scrollIndicator = document.createElement('div');
    scrollIndicator.id = 'scroll-progress-indicator';
    scrollIndicator.style.cssText = `
        position: fixed;
        top: 0;
        left: 0;
        width: 0%;
        height: 3px;
        background: linear-gradient(to right, #6366f1, #8b5cf6);
        z-index: 10000;
        transition: width 0.3s ease;
    `;
    document.body.appendChild(scrollIndicator);

    window.addEventListener('scroll', function() {
        const scrollTotal = document.documentElement.scrollHeight - window.innerHeight;
        const scrollProgress = (window.pageYOffset / scrollTotal) * 100;
        scrollIndicator.style.width = scrollProgress + '%';
    });
}

// Initialize scroll indicators when page is loaded
if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', addScrollIndicators);
} else {
    addScrollIndicators();
}

// Export utility functions for use in other scripts
window.scrollbarUtils = {
    smoothScrollTo,
    addScrollIndicators
};
