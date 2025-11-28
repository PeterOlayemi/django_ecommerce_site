function toggleMenu() {
    document.querySelector('.nav-links').classList.toggle('mobile-open');
}

// IntersectionObserver reveal
const reveals = document.querySelectorAll('.reveal');
const io = new IntersectionObserver((entries)=>{
    entries.forEach(e=>{ if(e.isIntersecting) e.target.classList.add('is-visible'); });
},{threshold:0.12});
reveals.forEach(r=>io.observe(r));

// Parallax hero background
const parallaxEl = document.getElementById('heroParallax');
window.addEventListener('scroll', ()=>{
    const offset = window.scrollY * 0.12;
    if(parallaxEl) parallaxEl.style.backgroundPosition = `center ${50 - offset}%`;
});

// Simple testimonials carousel
(function(){
    const carousel = document.getElementById('testiCarousel');
    if(!carousel) return;
    const items = Array.from(carousel.querySelectorAll('.testimonial'));
    let idx=0;
    function show(n){
    items.forEach((it,i)=> it.style.display = (i===n)?'flex':'none');
    }
    show(idx);
    setInterval(()=>{ idx = (idx+1)%items.length; show(idx); },4000);
})();

// Countdown timer (example: ends today at 23:59 UTC local)
(function(){
    const el = document.getElementById('countdown');
    if(!el) return;
    // end time: today 23:59 local
    const now = new Date();
    const end = new Date(now.getFullYear(), now.getMonth(), now.getDate(), 23,59,59);
    function tick(){
    const s = Math.max(0, Math.floor((end - new Date()) / 1000));
    const h = String(Math.floor(s/3600)).padStart(2,'0');
    const m = String(Math.floor((s%3600)/60)).padStart(2,'0');
    const sec = String(s%60).padStart(2,'0');
    el.textContent = `${h}:${m}:${sec}`;
    }
    tick(); setInterval(tick,1000);
})();

// Button ripple effect
document.querySelectorAll('.btn').forEach(btn=>{
    btn.addEventListener('click', (e)=>{
    const r = document.createElement('span');
    r.style.position='absolute'; r.style.borderRadius='50%'; r.style.transform='scale(0)';
    r.style.width=r.style.height='120px'; r.style.left=(e.offsetX-60)+'px'; r.style.top=(e.offsetY-60)+'px';
    r.style.background='radial-gradient(circle, rgba(var(--accent-1),0.18), rgba(var(--accent-2),0.06))';
    r.style.pointerEvents='none'; r.style.opacity='0.9'; r.style.transition='transform .6s var(--ease), opacity .6s var(--ease)';
    btn.style.position='relative'; btn.appendChild(r);
    requestAnimationFrame(()=>{ r.style.transform='scale(1)'; r.style.opacity='0'; });
    setTimeout(()=>r.remove(),700);
    });
});

// Accessibility: prefers-reduced-motion
if(window.matchMedia('(prefers-reduced-motion: reduce)').matches){
    document.querySelectorAll('.reveal').forEach(el=>{ el.style.transition='none'; el.classList.add('is-visible'); });
}
