// =========================================
//  법무법인 문평 — 통합 스크립트
// =========================================


document.addEventListener('DOMContentLoaded', () => {

  // ─── 1. 네비게이션: 히어로 섹션 안에서는 다크, 벗어나면 화이트 ───
  const navbar = document.getElementById('navbar');
  const hero   = document.getElementById('hero');
  if (navbar) {
    function updateNavbar() {
      const threshold = hero ? hero.offsetHeight - navbar.offsetHeight : 40;
      if (window.scrollY < threshold) {
        navbar.classList.add('at-top');
      } else {
        navbar.classList.remove('at-top');
      }
    }
    window.addEventListener('scroll', updateNavbar, { passive: true });
    updateNavbar();
  }

  // ─── 2. 모바일 메뉴 토글 ───────────────────────────
  const navToggle = document.getElementById('navToggle');
  const navMobile = document.getElementById('navMobile');
  if (navToggle && navMobile) {
    navToggle.addEventListener('click', () => {
      navMobile.classList.toggle('open');
    });
    // 모바일 메뉴 링크 클릭 시 닫기
    navMobile.querySelectorAll('a').forEach(link => {
      link.addEventListener('click', () => {
        navMobile.classList.remove('open');
      });
    });
  }

  // ─── 3. 케이스 슬라이더 ─────────────────────────────
  const slidesContainer = document.getElementById('slidesContainer');
  const dotsContainer   = document.getElementById('sliderDots');
  const prevBtn         = document.getElementById('prevBtn');
  const nextBtn         = document.getElementById('nextBtn');

  if (slidesContainer && dotsContainer && prevBtn && nextBtn) {
    const slides = slidesContainer.querySelectorAll('.slide');
    let current  = 0;
    let autoTimer;

    // 점(dot) 생성
    slides.forEach((_, i) => {
      const dot = document.createElement('span');
      dot.className = 'dot' + (i === 0 ? ' active' : '');
      dot.addEventListener('click', () => goTo(i));
      dotsContainer.appendChild(dot);
    });

    function goTo(idx) {
      current = (idx + slides.length) % slides.length;
      slidesContainer.style.transform = `translateX(-${current * 100}%)`;
      dotsContainer.querySelectorAll('.dot').forEach((d, i) => {
        d.classList.toggle('active', i === current);
      });
    }

    prevBtn.addEventListener('click', () => {
      goTo(current - 1);
      resetAuto();
    });
    nextBtn.addEventListener('click', () => {
      goTo(current + 1);
      resetAuto();
    });

    // 자동 슬라이드 (5초)
    function startAuto() {
      autoTimer = setInterval(() => goTo(current + 1), 5000);
    }
    function resetAuto() {
      clearInterval(autoTimer);
      startAuto();
    }
    startAuto();

    // 터치 스와이프 지원
    let touchStartX = 0;
    slidesContainer.addEventListener('touchstart', e => {
      touchStartX = e.touches[0].clientX;
    }, { passive: true });
    slidesContainer.addEventListener('touchend', e => {
      const diff = touchStartX - e.changedTouches[0].clientX;
      if (Math.abs(diff) > 50) {
        goTo(diff > 0 ? current + 1 : current - 1);
        resetAuto();
      }
    }, { passive: true });
  }

  // ─── 히어로 요소 스크롤 애니메이션 ─────────────────────
  const heroAnimateEls = document.querySelectorAll('.hero-animate');
  if (hero && heroAnimateEls.length > 0) {
    const heroObserver = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          heroAnimateEls.forEach(el => el.classList.add('visible'));
        } else {
          heroAnimateEls.forEach(el => el.classList.remove('visible'));
        }
      });
    }, { threshold: 0.2 });
    heroObserver.observe(hero);
  }

  // ─── 4. 스크롤 애니메이션 (Intersection Observer) ───
  const fadeEls = document.querySelectorAll(
    '.stat-item, .practice-card, .member-card, .news-card, .branch-card, .about-text-area, .contact-info-block, .contact-grid > div'
  );

  if ('IntersectionObserver' in window && fadeEls.length > 0) {
    // 초기 상태
    fadeEls.forEach((el, i) => {
      el.style.opacity    = '0';
      el.style.transform  = 'translateY(24px)';
      el.style.transition = `opacity 0.5s ease ${(i % 6) * 0.08}s, transform 0.5s ease ${(i % 6) * 0.08}s`;
    });

    const observer = new IntersectionObserver((entries) => {
      entries.forEach(entry => {
        if (entry.isIntersecting) {
          entry.target.style.opacity   = '1';
          entry.target.style.transform = 'translateY(0)';
          observer.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12 });

    fadeEls.forEach(el => observer.observe(el));
  }

  // ─── 5. 현재 페이지 네비게이션 활성 표시 ────────────
  const currentPath = window.location.pathname.split('/').pop() || 'index.html';
  document.querySelectorAll('.nav-menu a, .nav-mobile a').forEach(link => {
    const linkPath = link.getAttribute('href').split('/').pop().split('#')[0] || 'index.html';
    if (linkPath === currentPath && !link.getAttribute('href').startsWith('#')) {
      link.classList.add('active');
    }
  });

  // ─── 6. 사건 카테고리 필터 ──────────────────────────
  const filterBtns = document.querySelectorAll('.filter-btn');
  const caseCards  = document.querySelectorAll('#casesGrid .news-card');

  if (filterBtns.length > 0) {
    filterBtns.forEach(btn => {
      btn.addEventListener('click', () => {
        const filter = btn.dataset.filter;

        // 버튼 활성화
        filterBtns.forEach(b => b.classList.remove('active'));
        btn.classList.add('active');

        // 카드 필터링
        caseCards.forEach(card => {
          if (filter === 'all' || card.dataset.category === filter) {
            card.classList.remove('hidden');
          } else {
            card.classList.add('hidden');
          }
        });
      });
    });
  }

  // ─── 7. 구성원 슬라이더 ─────────────────────────────
  const membersGrid = document.getElementById('membersGrid');
  const membersPrev = document.getElementById('membersPrev');
  const membersNext = document.getElementById('membersNext');
  if (membersGrid && membersPrev && membersNext) {
    const getScrollAmount = () => {
      const card = membersGrid.querySelector('.member-card');
      return card ? card.offsetWidth + 20 : 200;
    };
    membersPrev.addEventListener('click', () => {
      if (membersGrid.scrollLeft <= 1) {
        // 맨 왼쪽에서 왼쪽 누르면 → 맨 끝으로
        membersGrid.scrollTo({ left: membersGrid.scrollWidth, behavior: 'smooth' });
      } else {
        membersGrid.scrollBy({ left: -getScrollAmount(), behavior: 'smooth' });
      }
    });
    membersNext.addEventListener('click', () => {
      const maxScroll = membersGrid.scrollWidth - membersGrid.clientWidth;
      if (membersGrid.scrollLeft >= maxScroll - 1) {
        // 맨 오른쪽에서 오른쪽 누르면 → 맨 처음으로
        membersGrid.scrollTo({ left: 0, behavior: 'smooth' });
      } else {
        membersGrid.scrollBy({ left: getScrollAmount(), behavior: 'smooth' });
      }
    });
  }

  // ─── 8. 부드러운 앵커 스크롤 (같은 페이지 내) ───────
  document.querySelectorAll('a[href^="#"]').forEach(anchor => {
    anchor.addEventListener('click', e => {
      const targetId = anchor.getAttribute('href').slice(1);
      const target   = document.getElementById(targetId);
      if (target) {
        e.preventDefault();
        const navH = navbar ? navbar.offsetHeight : 72;
        window.scrollTo({
          top: target.offsetTop - navH - 16,
          behavior: 'smooth'
        });
      }
    });
  });

});
