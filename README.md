# 🐾 Pooch Gourmet Backend

**Django REST API · Smart Recommendation · Dog Nutrition Intelligence**

![Python](https://img.shields.io/badge/Python-3.11%2B-blue)
![Django](https://img.shields.io/badge/Django-5.2-success)
![DRF](https://img.shields.io/badge/DRF-REST%20API-red)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-pg__trgm-blueviolet)
![Storage](https://img.shields.io/badge/Storage-Tencent%20COS-orange)

---

## Project Overview

Pooch Gourmet is a dog-nutrition-focused e-commerce backend. It exposes a stateless JSON API for product discovery, nutritional guidance, recommendations, carts, orders, shipments, and admin management. The backend embeds domain logic for fuzzy search, similarity, personalized/global recommendations, dog calorie planning, and curated product suggestions so that frontend clients can stay thin.
It exposes a **stateless JSON API** for:

- 🐶 Product discovery & fuzzy search
- 🧠 Personalized & global recommendation systems
- 🍽️ Dog nutrition calculator (RER-based)
- 🛒 Cart, checkout, orders & shipments
- ⭐ Favorites & product reviews
- 🛠️ Admin-grade product & order management

> **Design philosophy:**  
> Heavy logic (search ranking, recommendations, nutrition formulas) lives in the backend, so frontend apps stay thin and fast.

---

## 🧠 Intelligent Systems at a Glance

- **Fuzzy Search** using PostgreSQL `pg_trgm`
- **Strict Similar Products** with weighted similarity & thresholds
- **Action-Based Recommendation Engine** with score decay
- **Dog Nutrition Calculator** (RER × adaptive multipliers)
- **Product Suggestion Engine** feeding the calculator
- **Favorites-Aware Personalization**
- **Human-friendly Indonesian explanations** with English internal keys

---

Key intelligent systems:

- Fuzzy search (PostgreSQL `pg_trgm`) with blended rank/distance scoring.
- Similar-product finder with weighted trigram similarity and a strict threshold to avoid noisy matches.
- Recommendation engine that tracks user actions with weights, decays staleness, and falls back to global totals/newest products.
- Dog nutrition calculator (RER × multiplier) and product suggestion scoring that feeds the calculator.
- Favorites that influence both personalization and product listing filters.
- Indonesian reasoning strings for users while keeping internal keys/logic in English.

---

## 🛠️ Technology Stack

| Layer         | Technology                         |
| ------------- | ---------------------------------- |
| Language      | Python 3.11+                       |
| Framework     | Django 5.2 + Django REST Framework |
| Database      | PostgreSQL + `pg_trgm`             |
| Auth          | SimpleJWT + Djoser (cookie-ready)  |
| Media Storage | Tencent Cloud Object Storage (COS) |
| Payments      | DOKU                               |
| Shipping      | RajaOngkir                         |
| Images        | Pillow (PIL) + COS imageInfo       |
| Search        | Trigram similarity + ranking       |

---

## 🧭 High-Level Architecture

**Principles**

- Stateless JWT-based authentication
  -> Stateless design: JWT authenticates requests; no server sessions are required for API usage.
- App-level domain separation
  -> Separation of concerns: each app isolates its models, serializers, and API views; shared utilities live in `utils/`.
- Heavy computation inside SQL where possible
- Deterministic and explainable scoring

**Request Flow**

- Flow:
  Client → DRF Views → Serializers & Validation → Domain Logic (search, scoring, calculator) → PostgreSQL / Tencent COS → JSON Response

---

## 📦 Application Modules

### 🐶 `apps/products`

**Responsibilities**

- Products, categories, variants, images
- Reviews & favorites
- Search, ranking & sorting
- Admin product management
- Core models: `Category`, `Product`, `ProductVariant`, `ProductImage`, `ProductReview`, `Favorite`.
- Core serializers: `ProductListSerializer`, `ProductDetailSerializer`, `AdminProductDetailSerializer`, `ProductVariantSerializer`, `ProductImageSerializer`, `ProductReviewSerializer`, `CategorySerializer`.
- Core APIs: product list/search, product detail (public/admin), favorite list/toggle, favorite IDs, review CRUD, category CRUD (admin), product CRUD & media management (admin), dummy bulk create.
- Business logic: fuzzy search + relevance scoring, price filtering and variant prioritization, recommendation-aware ordering, favorite filtering, review rating aggregation, COS media upload/cleanup.

**Key Logic**

- Fuzzy search + ranking
- Variant price prioritization
- Favorite-aware filtering
- Review rating aggregation
- COS image upload & cleanup

### 🧠 `apps/essentials`

**Purpose**

- Recommendation tracking
- Similar products
- Dog nutrition questionnaire & calculator
- Product suggestion logic

**Responsibilities**

- Core model: `Recommendation (user × product)`
- Core serializers: `RecommendationSerializer`, `DogQuestionnaireSerializer`.
- Core APIs: recommendation CRUD + action hooks, similar products, top recommended (global fallback to newest), nutrition questionnaire.

**Key Logic**

- Action-weighted scoring
- Staleness decay
- trigram-based similarity with strict threshold
- Strict similarity thresholding
- RER-based calorie computation
- Indonesian reasoning generation

### 🛒 `apps/orders`

**Responsibilities**

- Cart & cart items
- Checkout & orders
- Payments (DOKU)
- Shipments & delivery state

**Key Logic**

- Stock-safe checkout
- Order fulfillment hooks
- RajaOngkir weight-based shipping
- Payment state synchronization

**Cores**

- Core models: `Cart`, `CartItem`, `Order`, `Shipment`.
- Core serializers: `CartSerializer`, `CartItemSerializer`, `OrderSerializer`, `OrderListSerializer`, `OrderDetailSerializer`, `ShipmentSerializer`, `OrderPaymentInitSerializer`.
- Core APIs: cart CRUD, checkout, order CRUD/list/detail, payment initiation/status, DOKU notification, shipping cost calculator, admin order list/detail/delete, mark shipment shipped/delivered.
- Business logic: stock-aware cart updates, order fulfillment hook (deduct variant stock + create shipment), RajaOngkir weight-based pricing, DOKU payment state mapping, recommendation updates on cart/order actions.

### 👤 `apps/user`

- Purpose: user accounts, JWT login/register, Google social login, profile, addresses (with RajaOngkir IDs), admin user management.
- Core models: `User` (custom), `UserAddress`.
- Core serializers: `UserRegistrationSerializer`, `UserLoginSerializer`, `UserProfileSerializer`, `AdminProfileSerializer`, `UserListSerializer`, `UserUpdateSerializer`, `AdminUserDetailSerializer`, `AdminUserCreateSerializer`, `AdminUserUpdateSerializer`, `UserAddressSerializer`.
- Core APIs: login, register, logout, token refresh/verify, profile, phone update, address CRUD/primary selection, admin login/profile/user CRUD/search, Google provider auth.
- Business logic: cookie-friendly JWT, email uniqueness checks, address ownership validation, WIB time formatting, phone normalization, primary-address promotion.

### 🧩 Reserved Modules

- `apps/coupons` → future discounts
- `apps/blogs` → future content

---

## 🗃️ Database Models & Relationships

### Product catalog:

- `Category` 1→N `Product`.
- `Product` has fields: `name`, `description`, `review_rating` (avg), `sold_count`, `is_active`, FK `category`, timestamps; ordering `-updated_at`.
- `ProductVariant` FK to `Product`, unique together (`product`, `packaging_size`); `price`, `weight`, `stock_quantity`.
- `ProductImage` FK to `Product`, `is_cover` flag; optional `width`/`height` for display; uploaded_at timestamp.
- Indexes: trigram extension enabled by migration `0015_add_pg_trgm` to support search.

### Engagement:

- `Favorite` unique (`user`, `product`); indexes on `user` and `(user, product)` to accelerate favorite filtering/lookup.
- `ProductReview` FK to `Product`; fields `rating`, `comment`, reviewer metadata; `update_review_rating` recalculates average.
- `Recommendation` unique (`user`, `product`); counts per action, `score`, `last_action`, `reason`, timestamps; indexes on `(user, -score, -updated_at)`, `product`, `-updated_at` for fast personalized/global queries.

### Commerce:

- Cart → CartItems
  - `Cart` FK `user`, `is_active`; `CartItem` FK `cart`, `product`, optional `variant`, `quantity`, `total_price`, `total_weight`, `is_reviewed`.
- Order ← Cart
  - `Order` FK `user`, optional FK `cart`, unique `order_number`; payment metadata (`payment_due_at`, DOKU fields), shipping address text + RajaOngkir IDs, status choices.
- Shipment ← Order
  - `Shipment` FK `order`, unique `tracking_number`, timestamps.
- Users:
  - `User` uses string IDs, unique email; `auth_provider`, `is_staff`, timestamps.
  - `UserAddress` FK `user`, location names + RajaOngkir IDs (`province_id`, `city_id`, `district_id`, `sub_district_id`), `postal_code`, `street`, `is_primary`.
- Constraints/uniques: product variant uniqueness, favorite uniqueness, recommendation uniqueness, order_number uniqueness; recommendation score recalculation protected against negatives.

## 🔍 Search System — FULL LOGIC

**Endpoint**  
`ProductListView` (`GET /api/v1/products-list`), `is_active=True` only.

### Filters

- `keyword`
- `min_price`, `max_price`
  - Price filtering: `min_price`/`max_price` on `variants__price` (>=/<=); distinct enforced. Filters ignored if "any" or invalid.
- `type` (category keys)
  - Category filtering: `type` comma-separated keys; if not "all", filter by `category__key__in`.
- `favorite_only`
  - Favorite-only filter: `favorite_only=true/1/yes` requires authentication; otherwise returns none.
- `sort_by`, `sort_order`
- Pagination (`page_num`, `page_size`)

### Fuzzy Matching Rules

- Fuzzy search:
  - `search_query` taken from `keyword`; ignored if "any".
  - Cleaned to lowercase without quotes; trigram similarity on `name` plus trigram distance.
  - Thresholds: `min_sim = 0.05` if length > 5 else `0.01`; `max_distance = 0.9`.
  - Filter condition: `name__icontains` OR `similarity >= min_sim` OR `distance <= max_distance`.
  - Initial ordering: `-similarity`, then `distance`, `id`.

### Relevance Formula

`combined_score` = `0.60 × full-text rank  + 0.20 × trigram similarity  + 0.15 × fuzzy similarity  + 0.05 × (1 − trigram distance)`

- Relevance sort (default):
  - Applies only when `sort_by=relevance` and keyword provided.
  - Annotates:
    - `rank = SearchRank(SearchVector(name, description), search_query)`
    - `trigram = max(TrigramSimilarity(name, q), TrigramSimilarity(description, q))`
    - `fuzzy = TrigramSimilarity(name, clean_query)`
    - `fuzzy_dist = TrigramDistance(name, clean_query)`
    - `combined_score = 0.6*rank + 0.2*trigram + 0.15*fuzzy + 0.05*(1 - fuzzy_dist)`
  - Filters where any of `rank/trigram/fuzzy >= 0.05`.
  - Orders by combined_score (desc default, asc if `sort_order=asc`), then id.
- Other sorting:
  - `sort_by=price`: annotates `min_variant_price` limited to current min/max price bounds (defaults 0..999999999); filters to that range; orders by `min_variant_price` asc/desc then id.
  - `sort_by=name` or `created_at`: ordered with optional `sort_order`; default fallback `-created_at`.
- Variant price range priority: `ProductVariantSerializer` tags `_priority=1` if variant price matches current min/max filter; `ProductListSerializer` sorts variants by `_priority` desc then price asc; `_priority` stripped from response.
- Pagination: `OptionalPagination` always paginates; defaults `page_size=20`, `page_num` param, `max_page_size=50`; response includes pagination metadata.
- Side effects: authenticated searches with a keyword call `update_recommendation(user, product, "search")` for returned items.

### Recommendation-Aware Ordering

When:

- user is authenticated
- sorting by relevance
- no category/price filters

#### Summary

- Recommendation-aware ordering: when user is authenticated, `sort_by=relevance`, and no filters (min/max/category),
- products are reordered by the user’s recommendations weighted score: `weighted_score = score*0.8 + (1/(1+age_days))*0.2` where `age_days = (now - updated_at)/86400`. Preserved order via `Case` expression.

#### `weighted_score` = `0.8 × recommendation_score  + 0.2 × freshness_factor`

---

## 7. Similar Products System (FULL FORMULA)

- Entry: `get_similar_products(product, limit=8, strict_threshold=0.30)` in `apps/essentials/utils.py`, exposed via `GET /api/v1/essentials/similar-products/<product_id>/`.
- Scoring per candidate (active products excluding self):
  - `name_sim = trigram_similarity(candidate.name, product.name)`
  - `desc_sim = trigram_similarity(candidate.description, product.description)`
  - `category_score = 1.0` if same category else `0.0`
  - `similarity_score = 0.45*name_sim + 0.35*desc_sim + 0.20*category_score`
- Threshold: results filtered to `similarity_score > strict_threshold`; if none exceed threshold, returns an empty queryset (no fallback noise).
- Ordering: `-similarity_score`, limited to `limit`.
- Performance: single annotated queryset; uses `pg_trgm`; serializer caches similar lists per product to avoid repeated queries when embedding in product detail/admin detail.

## 8. Recommendation System (COMPLETE)

- Actions tracked (with reasons):
  - `search`: "Matched your search"
  - `view`: "Recently viewed"
  - `cart`: "Added to cart"
  - `order`: "Previously purchased"
  - `favorite`: "Marked as favorite"
  - `unfavorite`: "Removed from favorites"
- Weights (`ACTION_WEIGHTS`): search 1.0; view 2.0; cart 3.0; order 5.0; favorite 4.0; unfavorite -3.0.
- Score accumulation (`update_recommendation`):
  - Creates/locks recommendation per (user, product); counts increment per action (`search_count`, `view_count`, `add_to_cart_count`, `checkout_count`, `favorite_count` decremented on unfavorite but not below 0).
  - `score += weight` if weight != 0; clamped to a minimum of 0.
  - Stores `last_action` and `reason`.
  - Legacy `recalculate_score` can rebuild score from counts: `1*search + 2*view + 3*add_to_cart + 5*checkout + 4*favorite`.
- Personalized ranking (`get_personalized_recommended_products`):
  - Annotates `age_days = (now - updated_at)/86400`.
  - `weighted_score = score*0.8 + (1/(1+age_days))*0.2`.
  - Orders by `-weighted_score`, returns active products preserving order.
- Global ranking (`get_global_top_recommended_products`):
  - Aggregates `total_score = Sum(score)` per product across all users; orders desc; fetches active products preserving aggregated order.
- Fallback (`get_fallback_newest_products`): newest active products ordered by `-created_at`.
- Triggers:
  - Search results (authenticated, keyword) → action `search`.
  - Product detail view (non-admin paths) → action `view`.
  - Favorite add/remove → actions `favorite` / `unfavorite`.
  - Cart add (`CreateCartItemViewSet`) → action `cart`.
  - Order creation (`OrderViewSet.perform_create`) → action `order`.
  - Manual actions on `RecommendationViewSet`: `/search`, `/view`, `/add_to_cart`, `/checkout`.
- Skips: anonymous users (returns None/empty); unknown action types ignored safely.

## 9. Favorites System (LOGIC & SIDE EFFECTS)

- Toggle (`POST /api/v1/product/favorites/update-favorite`):
  - `type=add`: creates Favorite if active product exists; idempotent via `get_or_create`; triggers `update_recommendation(..., "favorite")` only when newly created.
  - `type=remove`: accepts single ID or list; deletes if exists, otherwise returns `not_favorited`; always calls `update_recommendation(..., "unfavorite")`.
- Listing:
  - `GET /api/v1/product/favorites`: paginated favorite products for the user.
  - `GET /api/v1/product/favorites/ids`: raw favorite product IDs for FE optimization.
- Effects:
  - Recommendation score increases by +4 on favorite, decreases by -3 on unfavorite (clamped at 0).
  - Favorite-only search filter uses favorite IDs for efficient filtering; serializer context can use provided favorite IDs to avoid extra queries.

## 10. Dog Nutrition Calculator (FORMULA-LEVEL DETAIL)

### 10.1 Age & Life Stage

- `age_years = (today.year - birth_year) + (today.month - birth_month)/12`, floored at 0, rounded to 2 decimals.
- Life stage: `<1 year → "puppy"`, `<=7 → "adult"`, else `"senior"`.

### 10.2 RER Formula

- `RER = 70 × (weight_kg ^ 0.75)` (weight_kg from `weight_grams/1000`).

### 10.3 Energy Multiplier (`_pro_energy_multiplier`)

- Inputs: `life_stage`, `age_years`, `activity_level` (`low`/`normal`/`high`), `neutered` (bool), `body_condition` (`underweight`/`normal`/`overweight`), `primary_goal`.
- Base by life stage:
  - Puppy: `<0.33y → 3.0`, `<0.75y → 2.5`, else → 2.0.
  - Adult: `1.8` if intact else `1.6`.
  - Senior: `1.4`.
- Activity adjustment: `low → mult*0.9`; `high → mult*1.2`.
- Condition/goal: `overweight` or `primary_goal=achieve_healthy_weight → mult*0.8`; `underweight → mult*1.1`.
- Clamp: `mult = max(0.8, min(mult, 4.0))`; rounded to 2 decimals.

### 10.4 Daily Energy

- `daily_kcal = RER × multiplier`; rounded to nearest integer in output.

### 10.5 Feeding Quantity

- `kcal_per_100g` from top suggested product via `estimate_kcal_for_product` or fallback `DEFAULT_KCAL_PER_100G = 380`.
- `grams_per_day = daily_kcal / (kcal_per_100g / 100)`; ceiled.
- `meals_per_day` default 2 if missing/invalid (<1); `grams_per_meal = ceil(grams_per_day / meals_per_day)`.

### 10.6 Percent Body Weight

- `percent_body_weight = (grams_per_day / (weight_kg × 1000)) × 100`; rounded to 2 decimals.

Rounding/defaults: RER and daily_kcal rounded to whole numbers; multiplier rounded to 2 decimals; grams ceiled; meals default to 2; kcal fallback to 380 if suggestions lack kcal data.

## 11. Product Suggestion Logic (SCORING SYSTEM)

- Entry: `suggest_products_for_dog` (used by nutrition questionnaire).
- Candidate pool: up to first 80 `is_active` products after excluding any whose name contains proteins in `avoid_proteins`.
- Scoring (start at 0):
  - `primary_goal`:
    - `achieve_healthy_weight`: name contains `weight|diet|slim|light` +3; description contains "low fat" +2.
    - `improve_digestion`: name contains `digest|sensitive|tummy|stomach` +3; description contains `digest` or `stomach` +2.
    - `reduce_allergic_reaction`: name has `hypoallergenic` or `limited ingredient` +4.
    - `maintain_puppy_health`: name has `puppy` +3.
    - `boost_wellness`: description has `all life stages` +2.
  - Current diet: if `current_diet` substring in name → +1.5.
  - Fresh food type: `raw_premium` with `raw` in name/description → +2; `dehydrated_premium` with `dehydrated` in name or `air-dried` in description → +2.
- Sorting: by score desc, then id asc; select products with `score > 0` up to `limit` (default 3).
- Enrichment:
  - `kcal_per_100g` via `estimate_kcal_for_product` (category key/name heuristics; see FOOD_KCAL_TABLE).
  - `kcal_from_top`: kcal of first suggestion (or fallback 380) fed into calculator.
  - Output includes `id`, `name`, slug (`slugify(name)`), `short_description` (first sentence or truncated 160 chars), and raw product for later reasoning.

## 12. Reasoning Generation (INDONESIAN OUTPUT)

- User-facing reasoning is Indonesian; internal logic and matching keys remain English (e.g., `life_stage`, `activity_level`, `grams_per_day`).
- Generated by `build_reasoning_list(product, dog_summary, primary_goal, avoid_ingredients)`:
  - Goal sentence using `human_goal` mapping (Indonesian phrases).
  - Functional tags extracted from product name (e.g., digestion, weight control, hypoallergenic, performance, puppy/senior suitability, vegetable/dairy hints) → Indonesian sentences.
  - Life stage/activity/body condition echoed using English keys inside Indonesian sentences (e.g., `life_stage: puppy`).
  - Avoidance statement listing requested avoided ingredients (or stating no conflicts).
  - Deduplication preserves order while removing repeats.

## 13. API Endpoints (VERIFIED LIST)

Auth/User:

- `POST /api/v1/login` (public) – JWT login; sets cookies.
- `POST /api/v1/register` (public) – user signup; sets cookies.
- `POST /api/v1/logout` (public) – clears auth cookies.
- `POST /api/v1/admin/login` (public) – admin-only login validation.
- `GET /api/v1/my-profile` (auth) – current user profile.
- `GET /api/v1/admin/my-profile` (auth staff) – admin profile.
- `PUT /api/v1/profile/phone-number` (auth) – update phone.
- `POST /api/v1/profile/create-address` (auth) – create address.
- `PUT /api/v1/profile/address/<address_id>/update-address` (auth owner) – update address.
- `DELETE /api/v1/profile/address/<address_id>/delete-address` (auth owner) – delete; promotes another primary if needed.
- `POST /api/v1/profile/address/<address_id>/set-primary` (auth owner) – set primary.
- `GET /api/v1/user/refresh/` (public) – refresh JWT (cookie-aware).
- `POST /api/v1/user/verify/` (public) – verify JWT (cookie-aware).
- `re_path /api/v1/o/<provider>` (public) – Google auth (GET for URL, POST for token exchange; adds `next_url`).
- Address lookup (public): `GET /api/v1/address/provinces`, `/kota?id_provinsi=`, `/kecamatan?id_kabupaten=`, `/desa?id_kecamatan=`.
- Admin users: `GET /api/v1/admin/users/search`, `GET /api/v1/admin/user/<pk>/details`, `PUT/PATCH /api/v1/admin/user/<pk>/update`, `POST /api/v1/admin/user/<pk>/delete`, `POST /api/v1/admin/users/create`.

Products (public unless noted):

- `GET /api/v1/products-list` – search/list with filters, pagination, recommendation-aware ordering.
- `GET /api/v1/product/<pk>/details` – product detail with optional similar/recommended embeds (flags `include_similar`, `include_recommended`).
- `GET /api/v1/product/favorites` (auth) – paginated favorites.
- `GET /api/v1/product/favorites/ids` (auth) – favorite product IDs.
- `POST /api/v1/product/favorites/update-favorite` (auth) – toggle add/remove.
- Reviews: `GET /api/v1/product/<product_id>/reviews` (paginated 5/page), `POST /api/v1/product/create-review` (auth; requires cart_item_id and product_id; supports list payload), `POST /api/v1/product/<review_id>/delete-review` (auth).
- Categories (router `/api/v1/categories/`): admin-only create/update/delete; list readable.
- Admin products: `POST /api/v1/admin/product/create-product`, `GET /api/v1/admin/product/<pk>/details`, `GET /api/v1/admin/products/search`, `PUT/PATCH /api/v1/admin/product/<pk>/update`, `POST /api/v1/admin/product/<pk>/update-image`, `POST /api/v1/admin/product/<pk>/delete`, `POST /api/v1/admin/product/<pk>/delete-image`.
- Dummy seed: `POST /api/v1/dummy/product/create-product` (admin).

Essentials:

- Recommendation router `/api/recommendations/` (auth read/write for owner); actions: `POST /api/recommendations/<pk>/search|view|add_to_cart|checkout`, `DELETE /api/recommendations/reset`.
- `GET /api/v1/essentials/similar-products/<product_id>/?limit=` – strict trigram similarity results.
- `GET /api/v1/essentials/top-recommended` – top 10 by global score, filled with newest if needed.
- `POST /api/v1/nutrition/questionnaire` – runs dog nutrition plan + product suggestions.

Orders & Cart:

- Router `/api/v1/orders/` (CRUD) and `/api/v1/shipments/` (auth user scope).
- `GET /api/v1/orders/list` – user orders; auto-refresh waiting_payment via DOKU status.
- `GET /api/v1/orders/<pk>/details` – user order detail.
- Cart: `GET /api/v1/cart/items`, `POST /api/v1/cart/<pk>/delete`, `POST /api/v1/cart/checkout` (creates order, DOKU payment session), `POST /api/v1/cart-item/create`, `PUT /api/v1/cart-item/<pk>/update`, `POST /api/v1/cart-item/<pk>/delete`.
- Payments: `POST /api/v1/orders/<order_id>/initiate-payment/`, `GET /api/v1/orders/<order_id>/payment-status/`, `POST /api/v1/payments/doku/notify/` (no auth; dev mode signature skipped).
- Shipping: `POST /api/v1/shipments/<shipment_id>/mark-shipped/` (admin/staff or owner), `POST /api/v1/shipments/<shipment_id>/mark-delivered/` (admin/staff or owner), `POST /api/v1/shipping/calculate-domestic-cost` (auth; uses active cart weight and RajaOngkir).
- Admin orders: `GET /api/v1/admin/orders-list`, `GET /api/v1/admin/<pk>/order-details`, `DELETE /api/v1/admin/order/<pk>/delete`.

Misc:

- `POST /api/v1/parse-url` – parse FE paths to product filters/IDs.
- `POST /api/v1/admin/parse-url` – admin path parsing for products/users.

## 14. Media Storage (Tencent COS)

- Flow (admin product image upload/update):
  - Validate extension (`.jpg,.jpeg,.png,.gif,.webp`) and size ≤ 5 MB (`COSUploadProductImageHelper.validate_image`).
  - Generate key (`products/<uuid>-<sanitized-product-name>.<ext>`), upload via `cos_client.put_object`; return `bucket_endpoint/key`.
  - Dimension extraction: try local PIL `Image.open`; if fails, call `<url>?imageInfo` to fetch width/height.
  - Database create `ProductImage` with `is_cover` first image; cover update resets others to false.
  - Cleanup: on validation/DB errors, uploaded keys are deleted via `cleanup_uploaded_files`; delete endpoints also remove COS objects when possible.
- Environment variables: `COS_ENDPOINT_URL`, `COS_BUCKET_NAME`, `COS_SECRET_ID`, `COS_SECRET_KEY`, `COS_REGION_NAME`.

## 15. Setup & Local Development

- Requirements: Python 3.11+, PostgreSQL with `pg_trgm` extension (migration `0015_add_pg_trgm` installs it).
- Environment: copy `.env` (keys: `SECRET_KEY`, DB creds, COS creds, DOKU creds, RajaOngkir API key/base URL, `ALLOWED_HOSTS`, JWT cookie settings).
- Install deps: `pip install -r requirements.txt`.
- Migrate: `python manage.py migrate`.
- Runserver: `python manage.py runserver 0.0.0.0:8000`.
- Admin/media: configure COS variables; local DEBUG uses `http://localhost:3000` base URLs for serializer links.

## 16. Performance & Optimization Notes

- Search/similar: relies on Postgres trigram indexes; combined scores computed in SQL annotations to avoid Python sorting overhead.
- Recommendations: indexed by `(user, -score, -updated_at)`; weighted scoring computed in DB; excludes already-returned IDs to minimize data transfer.
- Serializer caching: similar products cached per serializer instance to avoid duplicate queries; favorite IDs optionally pre-fetched to skip extra queries.
- Bulk operations: product variants bulk-created; shipments created atomically during fulfillment; recommendations updated within transactions.
- Prefetch/select: recommendation fetches include category/variants/images; search uses pagination to bound result sets.

## 17. Contribution & Workflow

- Branching/PR rules are not codified in the repository. Recommended: feature branches with PR review, keep migrations and tests in sync with model changes.
- Coding standards: follow existing DRF patterns, preserve English API keys, and Indonesian user-facing reasoning. Avoid changing weighted formulas or thresholds without updating this README.
- Before merging: run migrations, validate COS credentials for media changes, and consider adding tests around scoring/search changes.
