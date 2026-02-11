import numpy as np
from sklearn.preprocessing import StandardScaler, MinMaxScaler
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.feature_extraction.text import TfidfVectorizer
from django.db.models import Avg, Min, Max, Q
from apps.products.models import Product


def get_similar_products(product, limit=5, weights=None):
    """
    Keep this for reference.
    
    Returns a list of similar products based on multiple features:
      - Category (hard filter, with fallback)
      - Numeric features: price, review_rating, sold_count
      - Text features: name + description similarity (TF-IDF)
      - Smart weighting based on available data

    Basic usage
        similar = get_similar_products(product, limit=5)

    Custom weights (emphasize text similarity for description-heavy products)
        similar = get_similar_products(
            product, 
            limit=5,
            weights={'numeric': 0.3, 'text': 0.6, 'popularity': 0.1}
        )
    
    Args:
        product: The Product instance to find similarities for
        limit: Maximum number of similar products to return
        weights: Optional dict with keys 'numeric', 'text', 'popularity'
                 Default: {'numeric': 0.5, 'text': 0.3, 'popularity': 0.2}
    """
    # Default weights
    if weights is None:
        weights = {
            'numeric': 0.5,    # price + rating similarity
            'text': 0.3,       # description + name similarity
            'popularity': 0.2  # sold_count similarity
        }
    
    # Step 1: Get candidate products (prefer same category)
    candidates = Product.objects.filter(is_active=True).exclude(id=product.id)
    
    if product.category:
        same_category = candidates.filter(category=product.category)
        if same_category.count() >= limit:
            candidates = same_category
        else:
            # If not enough in same category, get related categories too
            candidates = candidates.filter(
                Q(category=product.category) | Q(category__isnull=True)
            )
    
    # Optimize query with select_related and prefetch_related
    candidates = candidates.select_related('category').prefetch_related('variants')
    
    if not candidates.exists():
        return []
    
    # Step 2: Prepare data structures
    numeric_features = []
    text_features = []
    valid_products = []
    
    for p in candidates:
        variant = p.variants.order_by('price').first()  # Get cheapest variant
        if variant:
            # Collect numeric features: [price, rating, sold_count]
            numeric_features.append([
                float(variant.price),
                float(p.review_rating),
                float(p.sold_count)
            ])
            
            # Collect text features: combine name and description
            text = f"{p.name} {p.description or ''}"
            text_features.append(text)
            
            valid_products.append(p)
    
    if not valid_products:
        return []
    
    # Get current product's features
    product_variant = product.variants.order_by('price').first()
    if not product_variant:
        return list(candidates[:limit])
    
    product_numeric = np.array([[
        float(product_variant.price),
        float(product.review_rating),
        float(product.sold_count)
    ]])
    product_text = f"{product.name} {product.description or ''}"
    
    # Step 3: Calculate numeric similarity
    X_numeric = np.array(numeric_features)
    
    # Use MinMaxScaler for better handling of different scales
    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X_numeric)
    product_scaled = scaler.transform(product_numeric)
    
    # Calculate similarity for each feature separately for better weighting
    numeric_similarities = []
    for i in range(X_scaled.shape[1]):
        sim = 1 - np.abs(X_scaled[:, i] - product_scaled[0, i])
        numeric_similarities.append(sim)
    
    # Weighted combination: price (40%), rating (40%), sold_count (20%)
    numeric_sim = (
        0.4 * numeric_similarities[0] +  # price
        0.4 * numeric_similarities[1] +  # rating
        0.2 * numeric_similarities[2]    # sold_count
    )
    
    # Step 4: Calculate text similarity (TF-IDF)
    try:
        vectorizer = TfidfVectorizer(
            stop_words='english',
            max_features=100,  # Limit features for performance
            ngram_range=(1, 2),  # Include bigrams for better matching
            min_df=1,
            max_df=0.8
        )
        X_text = vectorizer.fit_transform(text_features)
        product_text_vec = vectorizer.transform([product_text])
        text_sim = cosine_similarity(product_text_vec, X_text)[0]
    except ValueError:
        # Handle case where text features are too sparse
        text_sim = np.zeros(len(valid_products))
    
    # Step 5: Calculate popularity similarity (based on sold_count)
    popularity_features = X_numeric[:, 2].reshape(-1, 1)
    product_popularity = product_numeric[:, 2].reshape(-1, 1)
    
    if popularity_features.max() > 0:
        pop_scaler = MinMaxScaler()
        pop_scaled = pop_scaler.fit_transform(popularity_features)
        prod_pop_scaled = pop_scaler.transform(product_popularity)
        popularity_sim = 1 - np.abs(pop_scaled.flatten() - prod_pop_scaled[0])
    else:
        popularity_sim = np.ones(len(valid_products))
    
    # Step 6: Combine all similarities with weights
    combined_sim = (
        weights['numeric'] * numeric_sim +
        weights['text'] * text_sim +
        weights['popularity'] * popularity_sim
    )
    
    # Step 7: Apply category boost (if same category, add bonus)
    if product.category:
        category_boost = np.array([
            0.1 if p.category_id == product.category_id else 0
            for p in valid_products
        ])
        combined_sim += category_boost
    
    # Step 8: Rank and return top-N
    scored = list(zip(valid_products, combined_sim))
    scored = sorted(scored, key=lambda x: x[1], reverse=True)
    
    similar_products = [p for p, score in scored[:limit]]
    
    return similar_products


def get_similar_products_with_scores(product, limit=5, weights=None):
    """
    Same as get_similar_products but returns tuples of (product, similarity_score)
    Useful for debugging or displaying similarity percentages
    """
    if weights is None:
        weights = {
            'numeric': 0.5,
            'text': 0.3,
            'popularity': 0.2
        }
    
    # [Same logic as above, but return the scored list]
    candidates = Product.objects.filter(is_active=True).exclude(id=product.id)
    
    if product.category:
        same_category = candidates.filter(category=product.category)
        if same_category.count() >= limit:
            candidates = same_category
    
    candidates = candidates.select_related('category').prefetch_related('variants')
    
    if not candidates.exists():
        return []
    
    numeric_features = []
    text_features = []
    valid_products = []
    
    for p in candidates:
        variant = p.variants.order_by('price').first()
        if variant:
            numeric_features.append([
                float(variant.price),
                float(p.review_rating),
                float(p.sold_count)
            ])
            text_features.append(f"{p.name} {p.description or ''}")
            valid_products.append(p)
    
    if not valid_products:
        return []
    
    product_variant = product.variants.order_by('price').first()
    if not product_variant:
        return [(p, 0.0) for p in list(candidates[:limit])]
    
    product_numeric = np.array([[
        float(product_variant.price),
        float(product.review_rating),
        float(product.sold_count)
    ]])
    product_text = f"{product.name} {product.description or ''}"
    
    X_numeric = np.array(numeric_features)
    scaler = MinMaxScaler()
    X_scaled = scaler.fit_transform(X_numeric)
    product_scaled = scaler.transform(product_numeric)
    
    numeric_similarities = []
    for i in range(X_scaled.shape[1]):
        sim = 1 - np.abs(X_scaled[:, i] - product_scaled[0, i])
        numeric_similarities.append(sim)
    
    numeric_sim = (
        0.4 * numeric_similarities[0] +
        0.4 * numeric_similarities[1] +
        0.2 * numeric_similarities[2]
    )
    
    try:
        vectorizer = TfidfVectorizer(
            stop_words='english',
            max_features=100,
            ngram_range=(1, 2),
            min_df=1,
            max_df=0.8
        )
        X_text = vectorizer.fit_transform(text_features)
        product_text_vec = vectorizer.transform([product_text])
        text_sim = cosine_similarity(product_text_vec, X_text)[0]
    except ValueError:
        text_sim = np.zeros(len(valid_products))
    
    popularity_features = X_numeric[:, 2].reshape(-1, 1)
    product_popularity = product_numeric[:, 2].reshape(-1, 1)
    
    if popularity_features.max() > 0:
        pop_scaler = MinMaxScaler()
        pop_scaled = pop_scaler.fit_transform(popularity_features)
        prod_pop_scaled = pop_scaler.transform(product_popularity)
        popularity_sim = 1 - np.abs(pop_scaled.flatten() - prod_pop_scaled[0])
    else:
        popularity_sim = np.ones(len(valid_products))
    
    combined_sim = (
        weights['numeric'] * numeric_sim +
        weights['text'] * text_sim +
        weights['popularity'] * popularity_sim
    )
    
    if product.category:
        category_boost = np.array([
            0.1 if p.category_id == product.category_id else 0
            for p in valid_products
        ])
        combined_sim += category_boost
    
    scored = list(zip(valid_products, combined_sim))
    scored = sorted(scored, key=lambda x: x[1], reverse=True)
    
    return scored[:limit]