const form = document.getElementById('scrape-form');
const urlInput = document.getElementById('map-url');
const feedback = document.getElementById('feedback');
const loader = document.getElementById('loader');
const resultsSection = document.getElementById('results');
const reviewsContainer = document.getElementById('reviews-container');
const companyNameEl = document.getElementById('company-name');
const summaryEl = document.getElementById('summary');
const analyzeBtn = document.getElementById('analyze-btn');
const backToTopBtn = document.getElementById('back-to-top');
const reviewTemplate = document.getElementById('review-template');

const setLoading = (isLoading) => {
    loader.hidden = !isLoading;
    analyzeBtn.disabled = isLoading;
    urlInput.disabled = isLoading;
    if (isLoading) {
        feedback.textContent = '';
        feedback.classList.remove('error');
        resultsSection.hidden = true;
    }
};

const showFeedback = (message, type = 'info') => {
    feedback.textContent = message;
    if (type === 'error') {
        feedback.classList.add('error');
    } else {
        feedback.classList.remove('error');
    }
};

const resetResults = () => {
    reviewsContainer.innerHTML = '';
    companyNameEl.textContent = '';
    summaryEl.textContent = '';
    backToTopBtn.hidden = true;
};

const formatDate = (value) => {
    if (!value) return '';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) {
        return value;
    }
    return date.toLocaleString();
};

const extractText = (field, fallback = '') => {
    if (!field) return fallback;
    if (typeof field === 'string') return field;
    if (typeof field === 'object') {
        if (field.en) return field.en;
        const firstKey = Object.keys(field)[0];
        return field[firstKey] || fallback;
    }
    return fallback;
};

const buildRatingText = (rating) => {
    if (typeof rating !== 'number') return '';
    const rounded = Math.round((rating + Number.EPSILON) * 10) / 10;
    const fullStars = Math.floor(rating);
    const hasHalf = rating - fullStars >= 0.5;
    const stars = '★'.repeat(fullStars) + (hasHalf ? '½' : '');
    return `${stars || '★'} ${rounded.toFixed(1)} / 5`;
};

const extractOwnerResponse = (ownerResponses) => {
    if (!ownerResponses || typeof ownerResponses !== 'object') return '';
    const firstKey = Object.keys(ownerResponses)[0];
    if (!firstKey) return '';
    const response = ownerResponses[firstKey];
    if (!response) return '';
    return extractText(response.text || response, '');
};

const createReviewCard = (review) => {
    const fragment = reviewTemplate.content.cloneNode(true);
    const avatar = fragment.querySelector('.avatar');
    const author = fragment.querySelector('.author');
    const dateEl = fragment.querySelector('.review-date');
    const ratingEl = fragment.querySelector('.rating');
    const textEl = fragment.querySelector('.review-text');
    const likesEl = fragment.querySelector('.likes');
    const profileLink = fragment.querySelector('.profile-link');
    const ownerBlock = fragment.querySelector('.owner-response');
    const ownerText = fragment.querySelector('.response-text');

    const fallbackAvatar = `https://ui-avatars.com/api/?name=${encodeURIComponent(review.author || 'Guest')}&background=2563eb&color=fff&size=64`;
    avatar.src = review.profile_picture || fallbackAvatar;
    avatar.alt = `${review.author || '用户'}的头像`;

    author.textContent = review.author || '匿名用户';
    dateEl.textContent = formatDate(review.review_date || review.created_date);

    const reviewBody = extractText(review.description) || '（暂无评论内容）';
    textEl.textContent = reviewBody;

    const ratingText = buildRatingText(review.rating);
    if (ratingText) {
        ratingEl.textContent = ratingText;
    } else {
        ratingEl.textContent = '暂无评分';
    }

    const likes = typeof review.likes === 'number' ? review.likes : 0;
    if (likes > 0) {
        likesEl.textContent = `👍 ${likes}`;
        likesEl.hidden = false;
    }

    if (review.author_profile_url) {
        profileLink.href = review.author_profile_url;
        profileLink.hidden = false;
    }

    const ownerResponse = extractOwnerResponse(review.owner_responses);
    if (ownerResponse) {
        ownerText.textContent = ownerResponse;
        ownerBlock.hidden = false;
    }

    return fragment;
};

const renderResults = (payload) => {
    resetResults();

    const { company_name: companyName, total_reviews: total, reviews } = payload;
    if (!reviews || reviews.length === 0) {
        resultsSection.hidden = false;
        companyNameEl.textContent = companyName || '未找到餐厅';
        summaryEl.textContent = '暂未抓取到任何评论，请确认链接是否正确。';
        return;
    }

    companyNameEl.textContent = companyName || 'Google Maps 餐厅';
    const count = typeof total === 'number' ? total : reviews.length;
    summaryEl.textContent = `共 ${count} 条用户评价`;

    const fragment = document.createDocumentFragment();
    reviews.forEach((review) => {
        fragment.appendChild(createReviewCard(review));
    });
    reviewsContainer.appendChild(fragment);

    resultsSection.hidden = false;
    backToTopBtn.hidden = false;
};

const validateUrl = (value) => {
    try {
        const parsed = new URL(value);
        return parsed.protocol.startsWith('http');
    } catch (error) {
        return false;
    }
};

form.addEventListener('submit', async (event) => {
    event.preventDefault();
    const url = urlInput.value.trim();

    if (!validateUrl(url)) {
        showFeedback('请输入有效的 Google Maps 餐厅链接。', 'error');
        return;
    }

    setLoading(true);
    showFeedback('正在分析，请耐心等待…');

    try {
        const response = await fetch('/detect', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({ url }),
        });

        if (!response.ok) {
            const errorPayload = await response.json().catch(() => ({}));
            const message = errorPayload.error || '抓取失败，请稍后再试。';
            throw new Error(message);
        }

        const data = await response.json();
        renderResults(data);
        showFeedback('抓取完成！', 'info');
    } catch (error) {
        console.error(error);
        resetResults();
        resultsSection.hidden = true;
        showFeedback(error.message || '出现未知错误，请稍后再试。', 'error');
    } finally {
        setLoading(false);
    }
});

backToTopBtn.addEventListener('click', () => {
    window.scrollTo({ top: 0, behavior: 'smooth' });
});
