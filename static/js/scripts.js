// Small helpers. Every page also works without JavaScript.
document.documentElement.classList.add('js');

// Phone menu
const toggle = document.querySelector('.nav-toggle');
if (toggle) {
    const setOpen = (open) => toggle.setAttribute('aria-expanded', String(open));
    toggle.addEventListener('click', () => setOpen(toggle.getAttribute('aria-expanded') !== 'true'));
    document.addEventListener('keydown', (event) => {
        if (event.key === 'Escape' && toggle.getAttribute('aria-expanded') === 'true') {
            setOpen(false);
            toggle.focus();
        }
    });
}

// Plus and minus buttons for the number of guests
document.querySelectorAll('input[type="number"][name="guests"]').forEach((input) => {
    const box = document.createElement('div');
    box.className = 'stepper';
    input.replaceWith(box);
    const button = (text, label, step) => {
        const el = document.createElement('button');
        el.type = 'button';
        el.textContent = text;
        el.setAttribute('aria-label', label);
        el.addEventListener('click', () => {
            const min = Number(input.min || 1);
            const max = input.max ? Number(input.max) : Infinity;
            const next = (Number(input.value) || 0) + step;
            input.value = Math.min(max, Math.max(min, next));
        });
        return el;
    };
    if (!input.value) input.value = Math.min(2, Number(input.max) || 2);
    box.append(button('−', 'One guest fewer', -1), input, button('+', 'One more guest', 1));
});

// Show or hide what you type in a password box
document.querySelectorAll('input[type="password"]').forEach((input) => {
    const box = document.createElement('div');
    box.className = 'password';
    input.replaceWith(box);
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = 'Show';
    button.setAttribute('aria-label', 'Show password');
    button.addEventListener('click', () => {
        const hidden = input.type === 'password';
        input.type = hidden ? 'text' : 'password';
        button.textContent = hidden ? 'Hide' : 'Show';
        button.setAttribute('aria-label', hidden ? 'Hide password' : 'Show password');
    });
    box.append(input, button);
});
