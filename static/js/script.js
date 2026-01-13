document.addEventListener('DOMContentLoaded', function() {
    // Form toggle functionality
    const toggleButtons = document.querySelectorAll('.toggle-btn');
    const formWrappers = document.querySelectorAll('.form-wrapper');
    
    toggleButtons.forEach(button => {
        button.addEventListener('click', function() {
            const targetForm = this.getAttribute('data-form');
            
            // Update active button
            toggleButtons.forEach(btn => btn.classList.remove('active'));
            this.classList.add('active');
            
            // Show target form
            formWrappers.forEach(form => {
                form.classList.remove('active');
                if (form.id === `${targetForm}-form`) {
                    form.classList.add('active');
                }
            });
            
            // Scroll to top of form section when switching forms
            document.querySelector('.form-section').scrollTop = 0;
            
            // Update URL without page reload
            history.replaceState(null, null, `#${targetForm}`);
        });
    });
    
    // Check URL hash on page load to show correct form
    function checkHash() {
        const hash = window.location.hash.substring(1);
        if (hash === 'signup') {
            document.querySelector('.toggle-btn[data-form="signup"]').click();
        } else {
            document.querySelector('.toggle-btn[data-form="login"]').click();
        }
    }
    
    // Check hash on page load
    checkHash();
    
    // Auto-focus on first input of active form
    const activeForm = document.querySelector('.form-wrapper.active');
    if (activeForm) {
        const firstInput = activeForm.querySelector('.form-control');
        if (firstInput) {
            setTimeout(() => firstInput.focus(), 300);
        }
    }
    
    // Auto-submit search when Enter is pressed
    const searchInput = document.getElementById('search');
    if (searchInput) {
        searchInput.addEventListener('keypress', function(e) {
            if (e.key === 'Enter') {
                // Just let the form submit naturally when Enter is pressed in search
                // The form will handle the submission
            }
        });
    }
    
    // Auto-hide alerts after 5 seconds
    const alerts = document.querySelectorAll('.alert');
    alerts.forEach(alert => {
        setTimeout(() => {
            alert.style.opacity = '0';
            alert.style.transform = 'translateX(100%)';
            setTimeout(() => alert.remove(), 300);
        }, 5000);
        
        // Close button functionality
        const closeBtn = alert.querySelector('.close-btn');
        if (closeBtn) {
            closeBtn.addEventListener('click', function() {
                alert.style.opacity = '0';
                alert.style.transform = 'translateX(100%)';
                setTimeout(() => alert.remove(), 300);
            });
        }
    });
    
    // Add smooth animations for book cards
    const bookCards = document.querySelectorAll('.book-card');
    bookCards.forEach((card, index) => {
        card.style.animationDelay = `${index * 0.1}s`;
        card.classList.add('fade-in');
    });
    
    // Add confirmation for borrow requests
    const borrowLinks = document.querySelectorAll('.borrow-btn:not(.requested):not(.borrowed)');
    borrowLinks.forEach(link => {
        link.addEventListener('click', function(e) {
            if (!confirm('Are you sure you want to request this book?')) {
                e.preventDefault();
            }
        });
    });
});

// Add CSS for fade-in animation
const style = document.createElement('style');
style.textContent = `
    .fade-in {
        animation: fadeInUp 0.6s ease forwards;
        opacity: 0;
    }
    
    @keyframes fadeInUp {
        from {
            opacity: 0;
            transform: translateY(20px);
        }
        to {
            opacity: 1;
            transform: translateY(0);
        }
    }
    
    .filter-indicator {
        color: #4a90e2;
        font-weight: 600;
        margin-left: 0.5rem;
    }
    
    .active-filters {
        display: flex;
        flex-wrap: wrap;
        gap: 0.5rem;
        margin-top: 0.5rem;
    }
    
    .active-filter {
        background: #e3f2fd;
        color: #1976d2;
        padding: 4px 8px;
        border-radius: 4px;
        font-size: 0.8rem;
        font-weight: 500;
    }
`;
document.head.appendChild(style);