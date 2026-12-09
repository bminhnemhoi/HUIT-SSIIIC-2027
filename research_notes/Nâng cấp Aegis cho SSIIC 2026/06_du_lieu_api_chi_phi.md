# Data sources, APIs, channels and running costs in Vietnam for an AI emergency-response coordination system (observed 9 Dec 2026)

Reading notes for the writer:
- All prices/pages below were observed on 2026-12-09 unless a different date is given. "Search summary" means the fact came from a search-result digest and the page itself was not opened; treat those as lower confidence.
- Currency conversions use an ASSUMED rate of 26,000 VND per USD (not sourced in this session; replace with the bank rate of the day).
- Anything in "Inferences" is my own reasoning/arithmetic, not a sourced fact.

## 1. Citizen intake channels in Vietnam (Zalo, Facebook/Messenger, Telegram, SMS, voice/IVR, cell broadcast, 112)

### Takeaway
Zalo is the highest-reach channel (81-83M MAU) but its Open API is no longer free: since 1 Jun 2026 API/chatbot access needs the paid "Tăng trưởng" package (1.4M VND/6 months or 2.5M VND/year) on a verified OA; replies inside 48 h of the citizen's last interaction are free, proactive template messages cost about 200-300 VND, and SMS brandname about 650-900 VND. Public Facebook posts cannot be legally scraped (only Page content via an app-reviewed feature, or the researcher-only Meta Content Library), so the realistic intake design is "citizens write to our OA/bot/Page/hotline", with public-post monitoring limited to comments on the system's own Page.

### Cited Findings

**Reach**
- Vietnam late 2026: 102M population, 89.1M internet users (87.1%), 99.7M social-media user identities, 138M cellular connections; Facebook ad reach 77.6M; YouTube ad reach 63.9M; TikTok 18+ ad reach 99.7M; Zalo 81.3M monthly active users (company-reported, month not specified). Report published 5 Nov 2026 — [DataReportal Digital 2027: Vietnam](https://datareportal.com/reports/digital-2027-vietnam)
- Zalo reported 81.3M monthly active users and 2.2 billion messages per day in H1 2026 (search summary); a Q3 2026 wire item gives 82.6M MAU — [Znews](https://znews.vn/zalo-dat-81-3-trieu-nguoi-dung-voi-2-2-ty-tin-nhan-moi-ngay-post1673857.html)
- A different measurement (not comparable with DataReportal's ad reach) gives ~88.5M Facebook users in May 2026 and ~89.4M in June 2026 — [NapoleonCat](https://stats.napoleoncat.com/social-media-users-in-viet_nam/2026/)
- Zalo says it delivered nearly 1 billion disaster notifications/warnings to citizens in 2020-2025 (search summary) — [Nông nghiệp & Môi trường](https://nongnghiepmoitruong.vn/zalo-dua-gan-1-ty-thong-bao-canh-bao-thien-tai-toi-nguoi-dan-d803703.html)

**Zalo Official Account (OA) — packages, API access, limits**
- Official price list (verified OAs, incl. 10% VAT, applies from 01/06/2026): Cơ bản = default/free tier; Tiêu chuẩn 1,000,000 VND/year; Tăng trưởng 1,400,000 VND/6 months or 2,500,000 VND/year; Toàn diện 3,400,000 VND/6 months or 6,000,000 VND/year. Purchases are non-refundable and not transferable between OAs — [zalo.solutions/oa/pricing](https://zalo.solutions/oa/pricing)
- Zalo Open API integration and chatbot/automation are only in Tăng trưởng and Toàn diện; the FAQ states connecting third-party or internal software requires one of these two packages. API rate limit: Tăng trưởng 100 requests/minute, Toàn diện 2,000 requests/minute (the page says message-sending APIs such as ZBS Template Message are excluded from this limit). Authorized apps: 3 (Tăng trưởng) vs unlimited (Toàn diện) — [zalo.solutions/oa/pricing](https://zalo.solutions/oa/pricing)
- "Tin Tư vấn" (consultation messages) are free within 48 hours of the user's last interaction; outside that window they cost 55 VND each after the package quota (500/month Tăng trưởng, 2,000/month Toàn diện). Via OA OpenAPI the send window is limited to 7 days after last interaction (365 days in OA Manager). Staff seats: 3 / 5 / 15 / 100 by package. Prices checked by the author on 9 Nov 2026 — [QUASA, 12 Nov 2026](https://quasa.io/vi/media/chon-goi-zalo-oa-the-nao-khi-api-chi-mo-tu-tang-truong)
- Switching package mid-term forfeits unused quota and money already paid (e.g. Tiêu chuẩn then Tăng trưởng in the same year = 3.5M VND) — [QUASA](https://quasa.io/vi/media/chon-goi-zalo-oa-the-nao-khi-api-chi-mo-tu-tang-truong)
- OA group chat (GMF) monthly fees: 25,000 VND (10 members), 55,000 (50), 75,000 (100), 300,000 (1,000); OA-to-group messages free until 31/12/2026 — [zalo.solutions/oa/pricing](https://zalo.solutions/oa/pricing)
- Webhook: when a user messages the OA, Zalo sends an HTTP request to the app's registered webhook URL; the docs have separate webhook sections for messages, follow/unfollow, OA-sent messages, call-ended events and OA group events — [Zalo for Developers: webhook overview](https://developers.zalo.me/docs/official-account/webhook/tong-quan), [user-sends-message event](https://developers.zalo.me/docs/official-account/webhook/tin-nhan/su-kien-nguoi-dung-gui-tin-nhan), [call-ended event](https://developers.zalo.me/docs/official-account/webhook/goi-thoai/su-kien-ket-thuc-cuoc-goi)
- Zalo added APIs/webhooks for anonymous (non-follower) users: anonymous_send_text, anonymous_send_image, anonymous_send_file, anonymous_send_sticker — [Zalo developer notification](https://developers.zalo.me/docs/api/developer-notification/thong-bao-them-moi-mot-so-api-va-webhook-giup-giao-tiep-voi-nguoi-dung-an-danh-post-6677)
- A known API error is `-213 User has not followed OA` (sending to a non-follower) — [Zalo developer community](https://developers.zalo.me/community/detail/80c7f83cc4792d277468)
- Third-party SDKs list OA webhook event classes for user image, audio, video and location messages (user_send_image / user_send_audio / user_send_video; location event class), and integrations chunk outbound text at 2,000 characters — [RedAI Zalo SDK README](https://app.unpkg.com/@warriorteam/redai-zalo-sdk@1.39.2/files/README.md) (third-party, not Zalo's own page)

**ZBS Template Message (formerly ZNS) — proactive notifications to a phone number/UID**
- From 01/01/2026 Zalo merged ZNS and UID messages into "ZBS Template Message" (search summary) — [AMIS MISA](https://amis.misa.vn/64134/); templates approved before 10 Dec 2025 must be re-created to send by UID, and since 10 Dec 2025 approved templates can be sent by UID or phone number — [Infobip Zalo docs](https://www.infobip.com/docs/zalo/message-templates)
- Official per-message prices (ex-VAT, charged on successful processing): OTP 300 VND; payment request 300; voucher 300; all other template types 200; second and further buttons +100 VND each; "response button" (beta) +100; call-authorization command 400. UID sends get a lower subsidy than phone-number sends (amount not stated) — [zalo.solutions/zns/pricing](https://zalo.solutions/zns/pricing)
- ZBS Template Message via API requires Tăng trưởng or Toàn diện — [zalo.solutions/oa/pricing](https://zalo.solutions/oa/pricing)
- Every template must be approved by Zalo before sending; one developer write-up puts review at 1-2 working days (not an official SLA) — [Viblo](https://viblo.asia/p/id-template-zns-la-gi-hieu-dung-ban-chat-cach-lay-va-tich-hop-api-chuan-thuc-te-y0VGwQd8VPA)

**Zalo Bot Platform (Telegram-style bot API, separate from OA)**
- HTTPS Bot API at `https://bot-api.zaloplatforms.com/bot<BOT_TOKEN>/<method>`; methods getMe, getUpdates (long polling, 30 s default; not usable while a webhook is set), setWebhook (HTTPS URL + secret_token of 8-256 chars delivered in header `X-Bot-Api-Secret-Token`), getWebhookInfo, deleteWebhook, testWebhook, sendMessage (1-2,000 chars), sendPhoto (by URL), sendSticker, sendVoice (.aac by URL, 1-1 chats only), sendChatAction. Inbound events: message.text.received, message.image.received, message.sticker.received, message.voice.received, message.unsupported.received (location is NOT listed) — [Zalo Bot Platform docs mirror (Context7)](https://context7.com/websites/bot_zaloplatforms/llms.txt?tokens=10000)

**Facebook / Messenger**
- Messenger standard messaging window is 24 hours after the user messages the Page; the Human Agent tag lets a human (not automation) reply for up to 7 days — [Meta Messenger Platform policy](https://developers.facebook.com/docs/messenger-platform/policy/policy-overview), [Human Agent feature](https://developers.facebook.com/docs/features-reference/human-agent)
- Reading public content of Pages you do not manage needs the "Page Public Content Access" feature, which requires App Review and business verification; in live mode an app cannot see any Page public content without it — [Meta Page Public Content Access](https://developers.facebook.com/docs/features-reference/page-public-content-access)
- Meta's terms forbid collecting data from its products by automated means without prior permission; developers must use Platform APIs, and attempting to access data not exposed by the APIs is itself a violation — [Meta: Automated Data Collection](https://developers.facebook.com/documentation/development/terms-and-policies/automated-data-collection)
- Meta Content Library/API (page last updated 30 Apr 2026) is free but restricted to researchers affiliated with academic or not-for-profit public-interest research organisations, reviewed independently by CASD, and used only inside Meta's Secure Research Environment or the SOMAR enclave; it covers Pages, groups, events and public profiles that are verified or have 100+ followers — [Meta Content Library and API](https://transparency.meta.com/researchtools/meta-content-library)
- Meta v. Bright Data is described by a law-firm note as a major, contested decision on scraping (court record should be checked before relying on it) — [Farella Braun + Martel](https://www.fbm.com/data-analytics/publications/major-decision-affects-law-of-scraping-and-online-data-collection-meta-platforms-v-bright-data/)
- Precedent in Vietnam for a compliant-looking pattern: thongtincuuho.org asked residents to post rescue requests as comments under rescue posts on the project's own social page; the system then detected, extracted, categorised and mapped them — [VnExpress International](https://e.vnexpress.net/news/tech/vietnam-innovation/it-engineers-develop-real-time-rescue-map-for-flood-hit-regions-in-4-hours-4949301.html)

**SMS brandname**
- Indicative market price for brandname SMS is 650-900 VND per message depending on carrier and type (CSKH vs advertising) (search summary; not a provider quote) — [AMIS MISA](https://amis.misa.vn/?p=72850)
- eSMS exposes an API to estimate the price of a CSKH message before sending (GET with phone, content, ApiKey, SecretKey, SmsType=2, Brandname); CSKH brandname = type 2, advertising = type 1; CSKH templates must be registered — [eSMS developer docs](https://developers.esms.vn/esms-api/ham-truy-xuat-va-dang-ky/ham-tam-tinh-gia-tin-nhan-cskh)
- Consumer (non-brandname) SMS is roughly 200-350 VND per message, for comparison (article updated Apr 2026) — [CellphoneS Sforum](https://cellphones.com.vn/sforum/1-tin-nhan-sms-bao-nhieu-tien)
- Decree 330/2026/NĐ-CP is cited as allowing suspension of brandname use for 1-3 months for some advertising-message violations (search summary) — [VietGuys on BrandsVietnam](https://www.brandsvietnam.com/congdong/topic/5-tieu-chi-chon-nha-cung-cap-sms-brandname-cho-ngan-hang-dam-bao-uy-tin-va-tuan-thu)

**Voice / IVR**
- Stringee Call API (USD, excludes telco fees): Free plan = 1,500 voice minutes, 4 concurrent calls (CCC), audio recording; Standard = 660 USD/year, 11,111 voice/video minutes, 20 CCC, overage 0.0066 USD/min audio and 0.0106 USD/min video; Growth = 3,432 USD/year, 62,500 minutes, 50 CCC; Enterprise >1M min/month on quote. Voice recording free; video recording 0.018 USD/min; platform minutes billed in 1-minute blocks, callout in 6 s + 1 s blocks; a 30-day free trial is advertised — [Stringee pricing](https://stringee.com/en/pricing-call)
- For comparison, Twilio lists Vietnam SIP trunking termination at 0.1907 USD/min (0.1737 USD/min mobile) (search summary) — [Twilio](https://www.twilio.com/en-us/sip-trunking/pricing/vn)

**State channels: 112 and cell broadcast**
- Under Decree 200/2025/NĐ-CP, hotline 112 receives incident/disaster reports nationwide 24/7, is interlinked with 113/114/115, and calls to it are free from fixed and mobile lines — [Tuổi Trẻ, 16 Sep 2025](https://tuoitre.vn/tin-tuc-sang-16-9-mien-cuoc-goi-den-tong-dai-112-tiep-nhan-thong-tin-su-co-thien-tai-tham-hoa-2025091523294837.htm), [MAE](https://en.mae.gov.vn/hotline-112-to-receive-disaster-and-emergency-reports-nationwide-9018.htm)
- A 5 Nov 2026 article reports that a new circular sets telecom operators' disaster-communication duties and mentions trials of Starlink and of a disaster-alert messaging solution written as "Call Broadcast" (probably Cell Broadcast; needs confirmation) (search summary) — [Báo Pháp Luật – Doanh nhân](https://doanhnhan.baophapluat.vn/doanh-nghiep-vien-thong-phai-san-sang-ung-cuu-khi-thien-tai.md)
- Carrier warning SMS in Vietnam have had integrity problems: subscribers received an old 2024 storm warning because of a technical error — [VietnamPlus](https://www.vietnamplus.vn/loi-ky-thuat-khien-nhieu-nguoi-dan-nhan-tin-nhan-canh-bao-bao-tu-nam-2024-post1120305.amp)
- Regional context: Thailand ran a nationwide cell-broadcast test on 20 Jan 2026; Malaysia scheduled live testing for 19 Nov 2026; India launched an indigenous cell-broadcast system in May 2026 — [VietnamPlus](https://en.vietnamplus.vn/thailand-tests-nationwide-disaster-alert-system-post336406.vnp), [NST](https://www.nst.com.my/amp/news/nation/2026/10/1553260/disaster-alert-cell-broadcast-system-final-phase-live-testing-nov-19), [News On Air](https://newsonair.gov.in/government-of-india-launches-indigenous-cell-broadcast-system-for-instant-disaster-alerts/)

### Inferences
- Zero-budget prototype (12 Dec): a real Zalo OA API integration is not free any more (minimum 1.4M VND for 6 months plus OA verification), so the cheapest credible demo channels are (a) a Zalo Bot Platform bot or Telegram bot using long polling (`getUpdates`), which needs no public webhook URL and therefore tolerates hall Wi-Fi/NAT, (b) a mobile web form/PWA, and (c) recorded webhook replays for the OA. Position Zalo OA + ZBS as the production channel.
- The 100 requests/minute limit of Tăng trưởng is tight for a surge (20,000 requests/day averages ~14/min, but each request triggers several API calls and peaks are bursty); a provincial pilot should budget Toàn diện (6M VND/year, 2,000 req/min).
- Because OA replies are free only within 48 h (and API sends only within 7 days), status updates should be sent while the conversation window is open; later proactive notices need ZBS templates (200 VND) pre-approved before the storm season, since approval takes days.
- Location intake: the Zalo Bot Platform does not list a location event, and OA location events are only confirmed via third-party SDKs; safest design is to accept a map pin via a web link/Mini App page or parse a pasted Google Maps link/coordinates.
- Social listening on arbitrary public Facebook groups is not legally available to a student team; the defensible claims are "own-Page comments + inbound messages + hotline", and "Meta Content Library if the university applies as a research institution".
- SMS brandname and cell broadcast are operator/government-controlled; a student system can integrate SMS via an aggregator (eSMS/SpeedSMS/Stringee) but cannot trigger cell broadcast — treat it as an upstream government channel the system would hand messages to.

### Gaps
- Exact official payloads/limits for OA `user_send_location`, `user_send_audio`, `user_send_image` (official page not retrievable in this session); test with a live webhook.
- Zalo Mini App: no current official fee/approval information found (only marketing articles); whether `getLocation`/`getPhoneNumber` carry fees is unverified.
- Zalo Bot Platform cost, rate limits and whether it is open to individuals were not in the docs mirror.
- No provider-published 2026 per-carrier price lists for eSMS, SpeedSMS, Viettel or VNPT brandname/shortcode were found (they quote on request); brandname registration fee and lead time unverified.
- Stringee VND callout rates, hotline-number rental and SIP details are not on the public page; no public prices found for VNPT/FPT/Viettel IVR/SIP.
- USSD: no information found. Telegram bot limits were not re-verified this session (well known to be free; check core.telegram.org).
- Whether Vietnam has an operational nationwide cell-broadcast alert service as of Dec 2026 could not be confirmed.

## 2. Maps, geocoding and routing for Vietnam (incl. post-1-July-2025 administrative units and offline tiles)

### Takeaway
Goong is the only Vietnamese provider with a fully public price list (about 1.5-3.5 USD per 1,000 geocodes, 2.5 USD per 1,000 directions, free tier capped at 30,000 requests/month and 5 req/s); VietMap gives a 500 requests/day trial key; TrackAsia is the one provider that documents an explicit old/new address switch for the 34-province reform. For a no-internet demo, a PMTiles extract served from localhost plus pre-geocoded demo addresses avoids every external call; the public Nominatim server is unusable for production (1 request/second, no autocomplete).

### Cited Findings
- Administrative reform: the National Assembly cut provincial-level units from 63 to 34 (28 provinces + 6 centrally-run cities) and a two-tier system (province + commune/ward, no district) took effect on 1 July 2025 — [Viet Nam News](https://vietnamnews.vn/politics-laws/1719423/parliament-passes-historic-resolution-to-cut-provinces-and-centrally-run-cities-from-63-to-34.html)
- Goong pricing (pay-as-you-go, USD per 1,000 requests, tiers <100K / 100-200K / 200-500K per month; >500K = quote): Map loads 3.00/2.75/2.50; Directions 2.50/2.15/2.00; Autocomplete 1.40/1.10/1.00; Place Detail 7.00/6.25/5.50; Reverse Geocoding 1.50/1.35/1.20; Forward Geocoding 3.50/3.15/2.80; Distance Matrix 2.50/2.15/2.00; Static Map 1.00/0.80/0.70 — [Goong pricing](https://goong.io/pricing-plans/)
- Goong free allowance: the page says new accounts get 100 USD credit but its comparison header says "$0 free credit/month" (inconsistent); free-tier caps are 30,000 API requests/month, 5 requests/second, about 1,000 map loads. Prepaid plans: Lite 30,000 req/month at 240 req/min (deposit <2M VND), Basic 100,000 at 300/min (>2M VND), Pro 200,000 at 420/min (>5M VND), Business 400,000 at 600/min (>10M VND) — [Goong pricing](https://goong.io/pricing-plans/)
- Goong describes its API as a drop-in replacement for Google Maps APIs (endpoint and key change only) (search summary) — [Goong pricing](https://goong.io/pricing-plans/)
- VietMap: a free development API key on sign-up; Trial accounts are limited to 500 requests/day and 100-200 requests/minute per API (Geocode 200/min, 500/day); billing is per "transaction", which is not always one request; paid rates are via sales (maps.info@vietmap.vn); the docs also advertise "free 60,000 transactions/month, free in 2 months" (scope unclear) (search summary) — [VietMap usage limits](https://maps.vietmap.vn/docs/map-api/console/usage-limitation/), [VietMap docs](https://maps.vietmap.vn/docs)
- TrackAsia geocoding returns old-boundary addresses by default; adding `new_admin=true&include_old_admin=true` returns the new address in `formatted_address` plus `old_formatted_address` — [TrackAsia news](https://track-asia.com/en/news/news/administrative-boundary-api-update-flexible-support-for-both-old-new-addresses)
- Amazon Location Service refreshed Vietnam data for the 34 provincial units (announcement Oct 2025) — [AWS What's New](https://aws.amazon.com/about-aws/whats-new/2025/10/amazon-location-service-new-admin-boundaries-vietnam)
- Google Maps only began updating Vietnam's new administrative boundaries around March 2026 — [Tuổi Trẻ News](https://news.tuoitre.vn/google-maps-begins-updating-vietnams-new-administrative-boundaries-103260320101445277.htm)
- Google Maps Platform replaced the 200 USD monthly credit with per-SKU free usage thresholds from 1 March 2025, and designated Places, Directions and Distance Matrix APIs as Legacy — [Google Maps Platform, March 2025 changes](https://developers.google.com/maps/billing-and-pricing/march-2025)
- An open-source administrative-unit database tracks the new units and can be used to map old to new names offline — [ThangLeQuoc/vietnamese-provinces-database](https://github.com/ThangLeQuoc/vietnamese-provinces-database/releases)
- Public Nominatim policy: absolute maximum 1 request/second per application (all users combined), no heavy use, bulk jobs single-threaded and results must be cached, client-side autocomplete prohibited, ODbL attribution; alternatives are commercial providers or self-hosting — [OSMF Nominatim Usage Policy](https://operations.osmfoundation.org/policies/nominatim/)
- PMTiles/Protomaps: `pmtiles extract` cuts a bounding-box extract from the daily planet build; `--maxzoom` controls size (each extra zoom level roughly doubles the file) and `--dry-run` prints the expected size; a city-scale extract can be under 1 MB to tens of MB — [Protomaps getting started](https://docs.protomaps.com/guide/getting-started), [Simon Willison TIL](https://til.simonwillison.net/gis/pmtiles)
- A hosted PMTiles file still needs HTTP range requests; for true offline use it must be bundled/served locally — [MapLibre Flutter PMTiles docs](https://maplibre.org/flutter-maplibre-gl/advanced/pmtiles/)
- Ready-made Vietnam OSM tile downloads exist (MapTiler dataset page; a community Vietnam PMTiles upload on Hugging Face containing roads/buildings) — [MapTiler Data: Vietnam](https://data.maptiler.com/downloads/dataset/osm/asia/vietnam), [HF dataset atemm99/national-map-tiles](https://huggingface.co/datasets/atemm99/national-map-tiles)
- Cost warning from practice: media coverage of the Oct 2025 volunteer rescue map describes server and Google Maps fees as costly for the two-person team — [VnExpress International](https://e.vnexpress.net/news/tech/vietnam-innovation/it-engineers-develop-real-time-rescue-map-for-flood-hit-regions-in-4-hours-4949301.html)

### Inferences
- With roughly one forward geocode, one reverse geocode and two routing/matrix calls per request, Goong pay-as-you-go costs up to ~10 USD per 1,000 rescue requests (3.50 + 1.50 + 2 x 2.50) — more than the whole "hybrid" AI layer in section 7; caching geocodes per commune/street and self-hosting routing (OSRM/Valhalla on OSM) removes most of it.
- Address handling must be dual-mode: citizens will keep writing pre-merger names (district, old province) for years. Keep an old-to-new alias table (from the open database above) and normalise before geocoding; show both in the dispatcher UI.
- Demo plan: MapLibre + a local PMTiles extract of the demo province at maxzoom 14-15, pre-computed geocodes for every scripted request, and pre-computed routes stored as GeoJSON; keep Goong/VietMap only as a "live" toggle.
- Flood-aware routing is not offered by any of these APIs; it has to be done on a self-hosted graph by removing/penalising edges inside flood polygons.

### Gaps
- Goong and VietMap documentation on post-merger (34-province) address support was not found; test real addresses from merged provinces.
- TrackAsia price list page returned 404 and Map4D pricing was not found; Mapbox pricing not checked.
- No independent accuracy benchmark of Vietnamese address geocoding (Goong vs VietMap vs Google vs Nominatim/Photon) was found.
- Actual size of a Vietnam or single-province PMTiles extract not measured (run `pmtiles extract --dry-run`).
- Overpass/Photon usage limits not checked this session.

## 3. Environmental / ground-truth data for verification and forecasting

### Takeaway
Machine-readable, legally clean sources are mostly global: Open-Meteo (free non-commercial, 10,000 calls/day, CC BY 4.0, includes a Flood API), Google Flood Forecasting API (free, CC BY 4.0, waitlist), Copernicus GFM Sentinel-1 flood extent (free, about 8 h after acquisition) and Copernicus EMS rapid-mapping products for the 2024-2025 Vietnam floods. Vietnamese official data (NCHMF bulletins, reservoir operations, vrain rainfall, HCMC cameras/flood sensors) is public to view but published as PDFs, web maps or partner-only feeds with no documented open API, so a pilot needs data-sharing agreements; a prototype should use cached snapshots.

### Cited Findings
- Open-Meteo free tier: 600 calls/minute, 5,000/hour, 10,000/day, 300,000/month, non-commercial use only; data licensed CC BY 4.0; APIs include Weather Forecast (ECMWF, GFS, ICON, JMA and others), Flood API, Historical Weather, Marine, Air Quality, Ensemble, Elevation and Geocoding; commercial plans are Standard (1M calls/month), Professional (5M), Enterprise (50M+), prices not shown on the page — [Open-Meteo pricing](https://open-meteo.com/en/pricing)
- Google Flood Forecasting API: public, no charge, data under CC BY 4.0; access requires joining a waitlist, then an API key and enabling the API in a Google Cloud project; offers `SearchGaugesByArea` and real-time riverine forecasts (a `floodStatus` REST resource exists); historical datasets: Inundation History (1999-2020) and GRRR (1981-2025) — [Google Flood Forecasting API](https://developers.google.com/flood-forecasting), [floodStatus reference](https://developers.google.com/flood-forecasting/rest/v1/floodStatus), [API waitlist](https://sites.research.google/gr/floodforecasting/api-waitlist)
- Vietnam appears in the Flood Hub country list (search summary; the page timed out when fetched directly) — [Flood Hub Help](https://support.google.com/flood-hub/answer/16508958?hl=en)
- Copernicus EMS Rapid Mapping activations for Vietnam: EMSR754 (flood after Typhoon Yagi, activated 11 Sep 2024, 11 areas of interest); EMSR844 (8 Oct 2025, floods along the Cau, Thuong, Ca Lo and Day rivers); EMSR848 (central Viet Nam floods, 30 Oct 2025; 38 maps produced by 24 Nov 2025) — [EMSR754](https://mapping.emergency.copernicus.eu/activations/EMSR754), [EMSR844 news](https://mapping.emergency.copernicus.eu/news/flood-in-viet-nam-emsr844/), [EMSR848 news](https://mapping.emergency.copernicus.eu/news/flood-in-central-viet-nam-emsr848/), [ReliefWeb ECHO Daily Flash 24 Nov 2025](https://reliefweb.int/report/viet-nam/viet-nam-floods-and-landslides-update-media-emsr848-nchmf-noa-echo-daily-flash-24-november-2025)
- Copernicus Global Flood Monitoring (GFM): fully automatic Sentinel-1 flood maps delivered within about 8 hours of acquisition, global coverage at 20 m, archive from 2015, free WMS-T plus an API for expert users; Sentinel-1C data integrated on 28 Oct 2025 — [GloFAS GFM technical information](https://global-flood.emergency.copernicus.eu/technical-information/glofas-gfm), [GFM intro, GloFAS meeting 2026](https://global-flood.emergency.copernicus.eu/media/events/9/gfm_intro_glofas_am_2026-tobias.pdf), [GFM Sentinel-1C news](https://global-flood.emergency.copernicus.eu/news/223-gfm-now-includes-data-from-sentinel-1c/)
- GFM API/portal endpoints listed on a 2023 poster: api.gfm.eodc.eu/v2 and portal.gfm.eodc.eu (verify they are current) — [GFM poster](https://emergency.copernicus.eu/downloads/GFM_poster.pdf)
- UNOSAT Sentinel-1 flood-extent layers for Vietnam (e.g. 2020 Ha Tinh, 2025 northern Vietnam) are published on HDX under CC BY-SA and are marked as not field-validated (search summary) — [catalog record](https://geo.btaa.org/catalog/e6ae4457-4d31-486c-b485-1ceb9198bf2c)
- NCHMF/kttv.gov.vn publishes hydrological forecast bulletins as PDFs with tables of observed (past 36 h) and forecast (next 36 h) water levels by station, reservoir bulletins ("holu": level, inflow, open gates, total outflow for Son La, Hoa Binh and others) and flash-flood/landslide bulletins ("lqsl"); bulletins point to a real-time flash-flood/landslide warning web page at luquetsatlo.nchmf.gov.vn. No API or open-data licence was found (search summary) — [hydrology bulletin example](https://kttv.gov.vn//upload/thuyvan1/2026/7/23/dbqg_tvhn_20260723_1030.pdf), [reservoir bulletin example](https://kttv.gov.vn//upload/thuyvan1/2026/8/30/dbqg_holu_20260830_1500.pdf), [flash-flood bulletin example, 23 Nov 2025](https://kttv.gov.vn//upload/thuyvan2/2025/11/23/dbqg_lqsl_20251123_1720.pdf)
- Reservoir releases: daily reservoir reports (inflow and spill in m3/s by hydropower lake) are republished by Tạp chí Công Thương; the Red River inter-reservoir operating procedure was updated by a Prime Minister decision in Oct 2026 (search summary) — [Tạp chí Công Thương example](https://tapchicongthuong.vn/muc-nuoc-ho-thuy-dien-ngay-25-10--ho-tri-an-ngung-xa-tran-112817.htm), [Decision 1936/QĐ-TTg, 6 Oct 2026](https://datafiles.chinhphu.vn/cpp/files/vbpq/2026/10/1936_qd-ttg_06102026_4-signed_1.pdf)
- Vrain (WATEC): more than 1,300 automatic rain gauges, real-time data supplied to provincial disaster-prevention offices; public web/app shows rainfall by station; hourly data, forecasts and station history were behind partner accounts (2020 information) (search summary) — [VnExpress International](https://e.vnexpress.net/news/tech/vietnam-innovation/vietnamese-rainfall-app-attracts-tens-of-thousands-of-users-5073443.html), [Voz forum post, 2020](https://voz.vn/p/4984260/)
- HCMC flood monitoring: UDI Maps (by the city's Urban Drainage Company) shows flooded streets, rainfall, tide and flood depth from automatic stations and patrol staff; in 2017 it had 30+ cameras and 32 pressure sensors at chronic flood points (old figures) — [VietNamNet](https://vietnamnet.vn/en/hcm-city-launches-mobile-app-to-facilitate-flood-warnings-E187917.html)
- HCMC traffic cameras are publicly viewable through giaothong.hochiminhcity.gov.vn ("Bản đồ giao thông thông minh") and the "TTGT TP Hồ Chí Minh" app (also on Zalo); an undated guide cites 685 cameras — [Tuổi Trẻ, Jan 2025](https://tuoitre.vn/nguoi-dan-tp-hcm-co-the-xem-camera-giao-thong-va-hoi-dap-truc-tuyen-20250119152331947.htm), [CellphoneS Sforum](https://cellphones.com.vn/sforum/thu-thuat-cach-xem-685-camera-giao-thong-khap-tp-hcm-bi-kip-mua-mua-bao)
- Power outages: EVN regional companies (EVNHANOI, EVNHCMC, EVNNPC, EVNCPC, EVNSPC) publish planned-outage lookups on their customer-care sites/apps and push schedules via Zalo after a customer code is linked; look-alike sites are a known problem (guides mostly from 2023) (search summary) — [LuatVietnam guide](https://luatvietnam.vn/linh-vuc-khac/cach-tra-cuu-lich-cat-dien-883-94123-article.html)
- Hanoi residents were reported to lack real-time street-flood warnings in 2026 (headline-level) — [VnExpress International](https://e.vnexpress.net/news/life/hanoians-struggle-to-navigate-flooded-streets-without-real-time-warnings-5123728.html)

### Inferences
- Verification logic that is implementable today without agreements: (1) rainfall/forecast at the reported point from Open-Meteo, (2) river discharge anomaly from the Open-Meteo Flood API or Google Flood Forecasting gauges, (3) Sentinel-1 flood polygons from GFM/EMS when a pass exists (latency of hours to days, so it corroborates rather than triggers), (4) density of independent nearby reports. Official water levels and reservoir releases can be added by parsing the public PDF bulletins, but that is brittle and licence-unclear.
- Satellite flood extent cannot verify an individual house in real time: Sentinel-1 revisit plus about 8 h processing means it is evidence for the area and for post-event evaluation; urban flash floods in HCMC are poorly captured by SAR.
- For a provincial pilot the realistic route to vrain, hydrological-station and camera feeds is a memorandum with the provincial disaster-prevention command (Ban Chỉ huy PCTT / Phòng thủ dân sự), which already receives vrain data.
- For the 12 Dec demo, cache one historical event's worth of environmental data as local JSON and replay it.

### Gaps
- VNDMS (vndms.dmc.gov.vn): no information on data access or licence found.
- Google Flood Forecasting API coverage list for Vietnam (riverine vs flash flood, number of gauges, lead time) not directly verified.
- GDACS, NASA FIRMS/GPM, JAXA (GSMaP/Today's Earth), GloFAS direct access and Windy API were not checked in this session.
- No machine-readable source for HCMC flood sensors, tide gauges, or real-time (unplanned) power-outage data was found; camera stream reuse terms are unknown.
- EVN reservoir portal (hochuathuydien.evn.com.vn) was not reachable through search; current status unverified.

## 4. Public data for realistic demo / evaluation sets (and ethical-legal constraints)

### Takeaway
No public, labelled dataset of Vietnamese rescue-request posts (Yagi 2024 or the Oct-Nov 2025 floods) was found; the volunteer maps did not publish exports. The defensible approach is a synthetic-but-grounded set: event timelines, places and magnitudes from official bulletins, Copernicus/UNOSAT flood extents and news, with request texts written or paraphrased by the team, plus consented voice recordings. Real posts contain names, phone numbers and home addresses of people in distress and fall under the Personal Data Protection Law in force since 1 Jan 2026.

### Cited Findings
- thongtincuuho.org was built overnight on 7-8 Oct 2025 by two engineers during the Thai Nguyen floods (after Typhoon Bualoi), by adapting a traffic map; residents post rescue requests as comments under the project's social posts, and the system extracts, categorises and maps them; it drew over 3,000 users in under a day and was extended to Bac Ninh, Bac Giang, Lang Son and Cao Bang with a map per locality; the article mentions neither an open-data export nor a verification/duplicate process — [VnExpress International](https://e.vnexpress.net/news/tech/vietnam-innovation/it-engineers-develop-real-time-rescue-map-for-flood-hit-regions-in-4-hours-4949301.html)
- Other coverage describes the pipeline as collecting posts every ten minutes, using AI to decide whether they are rescue/flood related, extracting addresses and plotting them, reaching 27,000 users by the end of 9 Oct 2025, with later expansion to Da Nang, Hue and (old) Quang Nam (search summary) — [Viet Nam News](https://vietnamnews.vn/society/1727142/vietnamese-developers-turn-data-into-hope-by-with-real-time-flood-rescue-map.html), [VOV World](https://m.vovworld.vn/en-US/thats-life/code-and-compassion-create-lifesaving-map-amid-devastating-floods-1432380.vov)
- During the Oct 2025 Thai Nguyen floods stranded residents sent GPS coordinates to seek rescue (headline) — [Tuổi Trẻ News](https://news.tuoitre.vn/vietnams-thai-nguyen-floods-break-historic-records-stranded-residents-send-gps-coordinates-to-seek-rescue-103251008111424188.htm)
- Nov 2025 south-central floods: by the morning of 20 Nov there were still thousands of online pleas for rescue from eastern Dak Lak (former Phu Yen); nearly 68,000 houses were flooded in Gia Lai, Dak Lak and Khanh Hoa; as of 06:30 on 21 Nov, 52 dead/missing and 67,717 houses flooded; a later tally cites 102 dead/missing and more than 13,000 billion VND damage (search summary) — [VTC News live, 20 Nov 2025](https://vtcnews.vn/truc-tiep-nguy-cap-mua-van-roi-nuoc-van-dang-nhieu-noi-khong-con-thay-mai-nha-ar988361.html), [VTC News](https://vtcnews.vn/25-nguoi-chet-va-mat-tich-dak-lak-cong-bo-tinh-huong-khan-cap-ve-thien-tai-ar988630.html), [Báo Lào Cai](https://baolaocai.vn/lu-lut-o-mien-trung-khien-102-nguoi-chet-va-mat-tich-thiet-hai-hon-13000-ty-dong-post887473.html)
- Typhoon Yagi (Sep 2024) situation reports, appeals and maps are aggregated on ReliefWeb — [ReliefWeb: Typhoon Yagi](https://reliefweb.int/disaster/tc-2024-000161-phl)
- Geospatial ground truth for replay: Copernicus EMS products for EMSR754/EMSR844/EMSR848 and UNOSAT flood extents (CC BY-SA) — [EMSR754](https://mapping.emergency.copernicus.eu/activations/EMSR754), [EMSR848](https://mapping.emergency.copernicus.eu/news/flood-in-central-viet-nam-emsr848/), [UNOSAT/HDX record](https://geo.btaa.org/catalog/e6ae4457-4d31-486c-b485-1ceb9198bf2c)
- English-language rescue-request research (Hurricane Harvey/Sandy tweets) reports strong class imbalance — in one dataset only about 7% of tweets were urgent (search summary; exact paper not opened) — [NSF public access repository](https://par.nsf.gov/servlets/purl/10207869)
- Vietnamese speech: PhoWhisper was fine-tuned on 844 hours of Vietnamese speech covering diverse accents and is evaluated on Common Voice-Vi, VIVOS and VLSP 2020 test sets (i.e. those are the standard open/shared-task ASR corpora) — [PhoWhisper paper](https://arxiv.org/abs/2406.02555v1), [vinai/PhoWhisper-large](https://huggingface.co/vinai/PhoWhisper-large)
- Legal frame: Law on Personal Data Protection No. 91/2025/QH15 (passed 26 Jun 2025) took effect 1 Jan 2026; Decree 356/2025/NĐ-CP (issued 31 Dec 2025) details it and replaced Decree 13/2023; Article 41 of the decree gives small enterprises and start-ups a 5-year grace period for some obligations and exempts household businesses/micro-enterprises (search summary) — [Law 91/2025/QH15 (English)](https://thuvienphapluat.vn/van-ban/EN/Bo-may-hanh-chinh/Law-91-2025-QH15-Personal-Data-Protection/665440/tieng-anh.aspx), [LuatVietnam](https://luatvietnam.vn/legal-updates/the-latest-law-on-personal-data-protection-and-the-guiding-documents-892-106778-article.html), [VCCI](https://www.vcci.com.vn/en/news/luat-bao-ve-du-lieu-ca-nhan-luu-y-ve-hanh-lang-phap-ly-moi-cho-doanh-nghiep)
- Administrative sanctions for personal-data violations are set by Decree 330/2026/NĐ-CP, effective 19 Aug 2026 (single source) — [EY alert](https://www.ey.com/content/dam/ey-unified-site/ey-com/vi-vn/technical/tax/documents/ey-vn-decree-330-providing-sanctions-for-personal-data-protection.pdf)
- Platform terms: automated collection from Facebook without permission is prohibited (see section 1) — [Meta: Automated Data Collection](https://developers.facebook.com/documentation/development/terms-and-policies/automated-data-collection)

### Inferences
- Recommended evaluation set recipe: (1) pick 2-3 real events (Yagi Sep 2024 north; Thai Nguyen Oct 2025; Dak Lak/Khanh Hoa Nov 2025) and take time, place, flood extent and severity from official/EMS sources; (2) write 300-1,000 request messages modelled on the styles reported in the press (rooftop, elderly/children, no phone battery, GPS pin, relayed by a relative in another city), deliberately including duplicates (same household reported by 3 relatives), stale reposts, vague addresses with pre-merger names, non-urgent supply requests and prank/irrelevant messages; (3) label urgency, people count, vulnerability, location and duplicate cluster ID by two annotators. Expect and reproduce a low urgent share (order of 10%).
- Anonymisation if any real text is used as a style reference: replace names, phone numbers, house numbers and licence plates with placeholders; move coordinates to the commune centroid or jitter by a few hundred metres; never redistribute faces/child images; keep no link from the paraphrase to the source post. State this in the methodology slide.
- Voice samples: have team members and volunteers (north/central/south accents) record scripted calls with written consent and add rain/wind/engine noise; no public corpus of Vietnamese emergency calls was found, and real 112/114/115 recordings are not public.
- Flood images: use press photos only for internal testing (copyright), or Creative-Commons/own photos for anything shown publicly.

### Gaps
- No public dataset or export of Yagi-2024 or Oct-Nov-2025 rescue requests was found (Hugging Face, arXiv and news searched); it may exist privately with the volunteer teams — worth asking the thongtincuuho.org developers directly.
- Licences of CrisisMMD, FloodNet, VIVOS, VLSP and other candidate image/speech corpora were not verified this session.
- Whether a university team qualifies for (and could obtain in time) Meta Content Library access was not tested.
- How the PDPL's emergency/vital-interest processing provisions apply to rescue requests relayed by third parties was not researched (needs the legal researcher's notes).

## 5. Model / API options and prices for the AI layer (late 2026)

### Takeaway
Small multimodal models now cost about 0.10 USD per million input tokens (Claude Haiku 5.5, GPT-6 Luna, Gemini 2.5 Flash-Lite), frontier models 4-8 USD in / 20-40 USD out, and realtime audio about 0.005 USD per input minute (Gemini Live) — so the AI layer is cheap relative to SMS and maps. Gemini is the only frontier vendor with a standing free tier (and free-tier Live models); the Claude API has no free tier (5 USD minimum). Vietnamese providers mostly quote on request; the one public figure found is FPT.AI speech-to-text at 700 VND per minute. Fully offline on a 16 GB laptop is feasible with a quantised 4-8B model plus PhoWhisper, at roughly 8-15 tokens/s on CPU.

### Cited Findings

**Anthropic Claude (USD per million tokens, input / output; cache read)**
- Claude Fable 5.2: 8 / 40 (cache read 0.20); Claude Opus 5.5: 4 / 20 (0.20); Claude Sonnet 5.5: 2 / 10 (0.10); Claude Haiku 5.5: 0.10 / 0.50 for prompts up to 100K tokens (0.50 / 2.50 above; cache read 0.01); Claude Haiku 4.5: 1 / 5. Batch API = 50% off; 5-minute cache writes cost 1.25x input — [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- The Claude API has no free tier or trial credits; minimum credit purchase is 5 USD; academic/research discounts "might be available" — [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)
- Newer Claude tokenizer (4.7 and later) produces about 30% more tokens for the same text than earlier models — [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)

**Google Gemini (standard paid tier, USD per million tokens)**
- Gemini 4 Carbon 4.00 / 20.00 (no free tier); Gemini 4 Neon 3.00 / 15.00; Gemini 4 Hydrogen 1.50 / 7.50 (free tier available); Gemini 3.8 Flash and 3.6 Flash 0.75 / 3.75 through 31 Dec 2026, rising to 1.50 / 7.50 from 1 Jan 2027 (free tier available); Gemini 3.5 Flash-Lite 0.30 / 2.50; Gemini 3.1 Flash-Lite 0.25 (0.50 audio) / 1.50; Gemini 2.5 Flash-Lite 0.10 (0.30 audio) / 0.40 — all three Flash-Lite models have a free tier. Gemini 4 Argon is deprecated and routes to Carbon after 15 Dec 2026. Batch/Flex tiers are roughly 50% of standard — [Gemini API pricing](https://aistudio.google.com/docs/pricing)
- Live API (realtime audio/video), Gemini 3.8 Live / Gemini 4 Live: input 0.75 text, audio 3.00 per M tokens or 0.005 USD/min, image/video 1.00 per M or 0.002 USD/min; output 4.50 text, audio 12.00 per M or 0.018 USD/min; free tier available. Gemini 3.5 Transcribe Live: 0.005 USD/min audio in — [Gemini API pricing](https://aistudio.google.com/docs/pricing)
- Gemini free-tier rate limits are per project, vary by model and are shown in AI Studio rather than as a fixed public table; daily quotas reset at midnight Pacific time; third-party figures conflict (e.g. 5 requests/minute quoted for a Flash model) (search summary) — [Gemini API rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)

**OpenAI (standard tier, USD per million tokens)**
- gpt-6.2-astra 8 / 40; gpt-6.2-sol 2 / 10; gpt-6.1-terra 1 / 5; gpt-6-luna 0.10 / 0.50; gpt-5-nano 0.05 / 0.40 — [OpenAI API pricing](https://developers.openai.com/api/docs/pricing)
- Realtime: gpt-realtime-2.1 audio 32 in / 64 out, text 4 / 24; gpt-realtime-2.1-mini audio 10 / 20, text 0.60 / 2.40. Transcription: gpt-4o-transcribe about 0.006 USD/min, gpt-4o-mini-transcribe about 0.003 USD/min, Whisper 0.006 USD/min. TTS: gpt-4o-mini-tts 0.60 text in / 12 audio out per M tokens; tts-1 15 USD per M characters — [OpenAI API pricing](https://developers.openai.com/api/docs/pricing)

**Vietnamese providers**
- FPT.AI speech-to-text list prices reported by a Vietnamese article: 2,000 minutes for 1,400,000 VND, 5,000 minutes for 3,100,000 VND, 10,000 minutes for 5,400,000 VND (700 / 620 / 540 VND per minute); the same article cites Google Cloud Speech-to-Text V2 from 0.016 USD/min (batch 0.003) (search summary) — [QUASA](https://quasa.io/vi/media/fptai-hay-google-speech-to-text-tieng-viet-can-do-bang-wer); FPT's own STT pricing page says to contact sales — [FPT.AI docs](https://docs.fpt.ai/docs/en/speech/documentation/stt-pricing)
- VNPT SmartVoice offers STT/TTS via web or API/SDK with no public prices; Viettel AI offers speech-to-text with API access, pricing not public — [VNPT SmartVoice](https://smartvoice.vnpt.vn/en), [Viettel AI speech-to-text](https://viettelai.vn/en/speech-to-text)
- FPT AI Factory GPU: H100 from about 2.54 USD/hour (GPU VM/AI Notebook, Southeast Asia) on FPT's own pages, 2.99 USD/GPU-hour on an Oct 2026 aggregator; per-second billing; new users reportedly get 100 USD credit (search summary; FPT marketing pages) — [FPT AI Factory](https://factory.fpt.ai/ai-insights/h100-cost), [amcompute H100 price index](https://www.amcompute.com/gpu-cloud-prices/h100)

**Free tiers and student credits**
- Azure for Students: 100 USD credit for 12 months, no credit card, renewable yearly while a student; 2026 forum threads report frequent activation problems via the GitHub Student Pack — [Azure for Students](https://azure.microsoft.com/free/students/)
- Other zero-cost allowances seen above: Gemini free tier (incl. Live models), Stringee free plan (1,500 voice minutes), Goong free tier (30,000 requests/month), VietMap trial (500 requests/day), Open-Meteo (10,000 calls/day non-commercial) — sources in sections 1-3.

**Offline / local**
- PhoWhisper-large WER: 8.14 (Common Voice-Vi), 4.67 (VIVOS), 13.75 (VLSP 2020 Task-1), 26.68 (VLSP 2020 Task-2); five model sizes (tiny to large) — [vinai/PhoWhisper-large](https://huggingface.co/vinai/PhoWhisper-large)
- Out-of-domain audio can reverse rankings: on sung Vietnamese, PhoWhisper-large scored 38.3 WER vs 20.1 for a fine-tuned Whisper-large-v2 — [VietLyrics paper](https://arxiv.org/pdf/2510.22295)
- Blog-grade guidance for a 16 GB RAM laptop without a discrete GPU: Qwen3 8B at Q4_K_M uses about 6 GB and runs at roughly 8-15 tokens/s on a modern x86 CPU (faster on Apple Silicon); other suggestions are quantised Gemma 3 4B, Qwen3 4B, Phi-4-mini (search summary) — [PromptQuorum guide](https://www.promptquorum.com/prompt-bites/best-local-llm-16gb-ram-laptop)
- Blog-grade GPU figures: an 8 GB card (RTX 3070 class) typically gives 40-80 tokens/s on a 7B model; an RTX 4080 16 GB measured about 62 tokens/s for qwen3:14b and about 140 tokens/s for gpt-oss:20b under Ollama (search summary) — [Micro Center guide](https://www.microcenter.com/site/mc-news/article/best-local-llms-8gb-16gb-32gb-memory-guide.aspx), [Glukhov benchmark](https://www.glukhov.org/nl/post/2026/01/choosing-best-llm-for-ollama-on-16gb-vram-gpu/)

### Inferences
- Vietnamese text is token-heavy and the newer Claude tokenizer adds about 30%, so budget 2-3 tokens per Vietnamese word when estimating.
- For the 12 Dec demo the cheapest reliable stack is: Gemini free tier (or Flash-Lite paid at cents per thousand requests) as the online path, with a local quantised 4-8B model + PhoWhisper-small/medium as the automatic offline fallback. On a CPU-only 16 GB laptop a 300-token structured extraction takes about 20-40 s at 8-15 tokens/s, so pre-compute results for the scripted scenario and run "live" local inference only on one or two showcase messages.
- Realtime voice triage with Gemini Live costs on the order of 0.01-0.02 USD per conversational minute (0.005 in + up to 0.018 out), far below a human call-taker minute; latency and Vietnamese dialect robustness must be tested, not assumed.
- Note the Gemini 3.8/3.6 Flash price doubles on 1 Jan 2027 — one week before the 8 Jan product demo; cost slides should use the 2027 price.
- Claude's pricing page lists no audio-input modality pricing, so a Claude-based pipeline needs a separate STT step (PhoWhisper, FPT, OpenAI or Gemini transcription).

### Gaps
- No public token/minute prices found for Viettel AI, VNPT AI, Zalo AI (KiLM/Kiki), GreenNode model APIs, VinBigdata ViGPT, or FPT AI Factory model-as-a-service.
- Google Cloud free trial, AWS Activate/Educate, GitHub Student Pack contents, NVIDIA and Hugging Face credits were not verified this session.
- No measured real-time factor for PhoWhisper / faster-whisper on a CPU laptop was found; no laptop figures for Gemma 4; no independent WER for Vietnamese regional dialects or noisy emergency audio on Gemini/OpenAI transcription.
- Exact Gemini free-tier quotas per model (needed to know whether a demo could exhaust them) must be read in AI Studio for the team's own project.

## 6. Hosting and data residency (Vietnamese clouds, Decree 53/2022, PDPL, Cybersecurity Law 2025, procurement expectations)

### Takeaway
A small in-country deployment is cheap: a 2 vCPU / 4 GB VM starts around 614,000 VND/month at Viettel IDC and a dedicated consumer-class GPU server rents for about 14-18 million VND/month. The legal direction (PDPL in force 1 Jan 2026, new Cybersecurity Law in force 1 Jul 2026, Decree 53/2022 localisation rules) plus the nature of the data (names, phones, home locations, health status of people in distress) makes "store and process in Vietnam, send only de-identified text to foreign model APIs or use local models" the believable government-facing design.

### Cited Findings
- Price ballparks (article dated 19 May 2026, written by GreenNode, i.e. a vendor): Viettel IDC 2 vCPU / 4 GB / 20 GB SSD from 614,000 VND/month; market tiers — basic (1-2 vCPU, 1-4 GB) 100,000-599,000 VND/month, mid (2-4 vCPU, 4-8 GB) 600,000-1,200,000, high (4-8+ vCPU, 16 GB+) 2,000,000-3,600,000+; GreenNode CPU instances from 212,850 VND/month; FPT Cloud and CMC Cloud do not publish text prices — [GreenNode blog](https://greennode.ai/blog/cloud-server-bang-gia-thue)
- GPU rental in Vietnam (same article): GreenNode RTX 4090/5090 14,357,707-18,107,707 VND/month; L40S/A40 20,246,569-29,357,707; H100 from 65,921,560; Viettel Cloud NVIDIA A30 from 14,600,000 VND/month (1 card, 8 vCPU, 16 GB) to 31,600,000 (2 cards); VinaHost V100 16 GB 6,300,000 VND/month — [GreenNode blog](https://greennode.ai/blog/cloud-server-bang-gia-thue)
- Decree 53/2022/NĐ-CP (effective 1 Oct 2022) details Article 26 of the 2018 Cybersecurity Law: data that must be stored in Vietnam includes personal information of service users in Vietnam and data created by service users in Vietnam; a "domestic enterprise" is one established under Vietnamese law with its head office in Vietnam; the storage form is decided by the enterprise; system logs for investigation must be kept at least 12 months; foreign enterprises must localise within 12 months of a Minister of Public Security decision (search summary of the decree and commentaries) — [Decree 53/2022 text](https://vbpl.vn/TW/Lists/vbpq/Attachments/180306/53.2022.ND.CP.doc), [VietTimes](https://viettimes.vn/nhung-loai-du-lieu-nao-phai-duoc-luu-tru-tai-viet-nam-post159713.html), [KPMG legal alert](https://advisory.kpmg.us:443/content/dam/kpmg/vn/pdf/Legal-Update/2022/9/legal-alert-for-decree-53-guiding-cybersecurity-law-vn.pdf)
- Cybersecurity Law No. 116/2025/QH15 was passed on 10 Dec 2025 and took effect on 1 Jul 2026; it consolidates the previous cybersecurity and information-safety rules into one framework — [EY](https://www.ey.com/vi_vn/technical/tax/tax-and-law-updates/luat-an-ninh-mang-2025-cua-viet-nam-cac-diem-chinh-va-yeu-cau-tuan-thu), [Allen & Gledhill](https://www.allenandgledhill.com/sg/publication/articles/32083/s-new-cybersecurity-law-to-come-into-effect-1-july-2026)
- A secondary legal site says the 2025 law requires servers holding original data to be located in Vietnam and a Vietnamese-citizen CISO for especially important systems (secondary source; check the statute) — [Luật Minh Khuê](https://luatminhkhue.vn/van-ban/luat-an-ninh-mang-nam-2025.aspx)
- Personal Data Protection Law 91/2025/QH15 in force 1 Jan 2026 with Decree 356/2025/NĐ-CP; sanctions under Decree 330/2026/NĐ-CP from 19 Aug 2026 (see section 4) — [LuatVietnam](https://luatvietnam.vn/legal-updates/the-latest-law-on-personal-data-protection-and-the-guiding-documents-892-106778-article.html)
- The Data Law No. 60/2024/QH15 (effective 1 Jul 2025) governs digital data generally, not only personal data (search summary) — [RecordingLaw overview](https://www.recordinglaw.com/vi/world-laws/world-data-privacy-laws/vietnam-data-privacy-laws/)
- Claude API data-residency option is US-only inference (`inference_geo: "us"`, 1.1x price); there is no Vietnam region — [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing)

### Inferences
- Minimal in-country footprint for a provincial pilot: 2-3 VMs (API + database + queue/worker) at mid/high tier is roughly 3-8 million VND/month; adding one RTX 4090/5090-class GPU server for local STT + small LLM brings it to roughly 18-26 million VND/month. This fixed cost dominates idle months.
- Believable architecture statement: raw requests (PII, audio, images, coordinates) are stored only on a Vietnamese cloud or the province's data centre; PII is masked before any call to a foreign model API; a fully local model path exists for agencies that forbid cross-border transfer; logs retained at least 12 months.
- Government buyers typically expect an information-system security level dossier ("hồ sơ đề xuất cấp độ an toàn hệ thống thông tin", historically under Decree 85/2016 and TCVN 11930) and in-country hosting; a system holding citizen emergency data would plausibly be proposed at level 3. This is background knowledge, not verified against the 2025 law's implementing decrees.
- Cross-border transfer of personal data to a foreign LLM API would trigger PDPL transfer-impact obligations; avoiding the transfer (masking/local models) is simpler than documenting it for a student team.

### Gaps
- Whether Decree 85/2016 and Decree 53/2022 remain in force unchanged after the 2025 Cybersecurity Law took effect (1 Jul 2026), and what the new implementing decrees require, was not confirmed.
- No first-party public price pages for VNPT Cloud, FPT Cloud, CMC Cloud or VNG Cloud were retrieved; the figures above come from one vendor-written comparison.
- Specific procurement requirements (e.g. Decision/Circular lists of approved cloud providers for government, required certifications) were not researched.
- PDPL rules on cross-border transfer and on processing without consent in emergencies were not read at article level in this session.

## 7. Cost model: per 1,000 rescue requests and per month for a provincial pilot

### Takeaway
With stated assumptions (about 7,500 input and 900 output tokens per request, 25% of requests with 45 s of audio), the AI layer costs roughly 50 USD per 1,000 requests all-frontier (range 31-97), about 6 USD hybrid (small model first, 15% escalated), and near zero marginal when local — so even a 100,000-request surge month is about 620 USD hybrid versus 5,000-9,700 USD all-frontier. In the hybrid design the AI is no longer the main cost: SMS fallback (650-900 VND each) and paid geocoding/routing (up to 10 USD per 1,000 requests) are larger, and in idle months fixed hosting dominates.

### Cited Findings
(Unit prices only; every total in this section is my own arithmetic and is listed under Inferences.)
- Frontier class: Claude Opus 5.5 4 / 20 USD per M tokens (cache read 0.20); Gemini 4 Carbon 4 / 20; Claude Fable 5.2 and gpt-6.2-astra 8 / 40 — [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing), [Gemini pricing](https://aistudio.google.com/docs/pricing), [OpenAI pricing](https://developers.openai.com/api/docs/pricing)
- Small class: Claude Haiku 5.5 0.10 / 0.50; gpt-6-luna 0.10 / 0.50; Gemini 2.5 Flash-Lite 0.10 / 0.40; Gemini 3.1 Flash-Lite 0.25 / 1.50 — same three pricing pages
- STT: gpt-4o-transcribe about 0.006 USD/min; Gemini Live audio input 0.005 USD/min; FPT.AI 700 VND/min at the 2,000-minute pack — [OpenAI pricing](https://developers.openai.com/api/docs/pricing), [Gemini pricing](https://aistudio.google.com/docs/pricing), [QUASA on FPT.AI](https://quasa.io/vi/media/fptai-hay-google-speech-to-text-tieng-viet-can-do-bang-wer)
- Messaging: Zalo OA reply within 48 h free, 55 VND outside; ZBS template 200-300 VND ex-VAT; SMS brandname 650-900 VND — [zalo.solutions/oa/pricing](https://zalo.solutions/oa/pricing), [zalo.solutions/zns/pricing](https://zalo.solutions/zns/pricing), [AMIS MISA](https://amis.misa.vn/?p=72850)
- Maps: Goong forward geocode 3.50, reverse 1.50, directions/distance matrix 2.50 USD per 1,000 (lowest tier) — [Goong pricing](https://goong.io/pricing-plans/)
- Fixed: Zalo OA Tăng trưởng 2.5M VND/year, Toàn diện 6M VND/year; Viettel IDC VM from 614,000 VND/month; GPU server 14.4-18.1M VND/month; Stringee Standard 660 USD/year — [zalo.solutions/oa/pricing](https://zalo.solutions/oa/pricing), [GreenNode blog](https://greennode.ai/blog/cloud-server-bang-gia-thue), [Stringee pricing](https://stringee.com/en/pricing-call)
- Claude Opus 5.5 / Fable-class models bill thinking tokens as output and thinking cannot be disabled on them — [Claude pricing](https://platform.claude.com/docs/en/about-claude/pricing) (billing), model behaviour per Anthropic's current API reference bundled with Claude Code (cached 2026-11-03)

### Inferences

**A. Assumptions (edit these first)**
- Channel mix per 1,000 requests: 600 text, 250 voice (average 45 s audio, so 187.5 audio minutes), 150 with one image (about 1,500 image tokens each); video treated as 2-3 sampled frames and folded into the image share.
- Pipeline tokens per request (input / of which static prompt that can be cached / output): extraction to JSON 1,800 / 1,500 / 300; verification against environmental context 2,300 / 1,200 / 200; priority + duplicate check 1,900 / 1,000 / 150; dispatcher report + citizen reply 1,200 / 800 / 250; image share +225 / 0 / 0. Total about 7,500 input (4,500 cacheable) and 900 output tokens per request, i.e. 7.5M input and 0.9M output tokens per 1,000 requests.
- Exchange rate 26,000 VND/USD (assumed). No retries, no agentic loops; a model with mandatory thinking can double billed output.

**B. Cost per 1,000 requests — AI layer only**

| Configuration | Calculation | USD per 1,000 | VND per request (approx.) |
|---|---|---|---|
| A. All-cloud frontier, 4/20 USD model, no caching | 7.5 x 4 + 0.9 x 20 = 48; + STT 187.5 min x 0.006 = 1.1 | about 49 | about 1,280 |
| A. Same with prompt caching (Opus 5.5: 3.0M fresh, 4.5M cache reads at 0.20) | 12 + 0.9 + 18 + 1.1 | about 32 | about 830 |
| A. Same, thinking doubles output | 30 + 36 + 1.1 | about 67 | about 1,740 |
| A. Top tier 8/40 USD (Fable 5.2 / gpt-6.2-astra), no caching | 60 + 36 + 1.1 | about 97 | about 2,520 |
| B. Hybrid: small model 0.10/0.50 for all steps + 15% of requests re-verified/prioritised on a 4/20 model (4,500 in / 400 out each) + cloud STT | (0.75 + 0.45) + (2.70 + 1.20) + 1.1 | about 6.2 (5-10 with thinking/retries) | about 160 |
| B. Hybrid with local PhoWhisper for STT | 1.20 + 3.90 | about 5.1 | about 130 |
| B. Hybrid using FPT.AI STT instead (187.5 min x 700 VND = 131,250 VND, about 5.0 USD) | 1.20 + 3.90 + 5.0 | about 10.1 | about 265 |
| C. Fully local (PhoWhisper + 4-8B LLM on own/rented GPU) | no API fees | 0 marginal; see fixed GPU cost below | electricity only |

**C. Non-AI variable costs per 1,000 requests (often larger than hybrid AI)**
- Messaging, 2 outbound messages per request: all via Zalo OA inside the 48 h window = 0 VND; if 20% of citizens need SMS fallback: 400 SMS x about 800 VND = 320,000 VND (about 12 USD); if all proactive via ZBS templates: 2,000 x 200 = 400,000 VND (about 15 USD) plus VAT.
- Maps on Goong pay-as-you-go: 1 forward geocode + 1 reverse geocode + 2 routing/matrix calls = up to 3.5 + 1.5 + 5.0 = 10 USD (about 260,000 VND); near 0 with caching + self-hosted OSM routing.
- Voice callbacks: Stringee platform fee 0.0066 USD/min over quota plus telco fees (not public).
- One mass warning to 100,000 citizens: about 20M VND via ZBS (200 VND) or 65-90M VND via SMS brandname.

**D. Monthly cost, provincial pilot**

Surge month = 5 days at 5,000-20,000 requests/day = 25,000-100,000 requests; idle month = under about 1,000 requests.

| Item | Idle month | Surge 25,000 requests | Surge 100,000 requests |
|---|---|---|---|
| AI layer, config A (49-97 USD/1k) | under 100 USD | 1,225-2,425 USD (32-63M VND) | 4,900-9,700 USD (127-252M VND) |
| AI layer, config B (about 6.2 USD/1k) | under 10 USD | about 155 USD (4.0M VND) | about 620 USD (16.1M VND) |
| AI layer, config C (GPU server rental, fixed) | 14.4-18.1M VND | 14.4-18.1M VND | 14.4-18.1M VND per GPU; 2-4 GPUs or cloud burst needed at this volume |
| Messaging (20% SMS fallback, 2 msgs/request) | negligible | about 8M VND | about 32M VND |
| Maps (Goong PAYG, 4 calls/request) | 0 (free tier) | about 250 USD (6.5M VND) | about 900-1,000 USD (23-26M VND) |
| Hosting, 2-3 in-country VMs | 3-8M VND | 3-8M VND | 3-8M VND (scale up for the week) |
| Zalo OA package (Toàn diện, 6M VND/year) | 0.5M VND | 0.5M VND | 0.5M VND |
| Voice platform (Stringee Standard, 660 USD/year) | about 1.4M VND | about 1.4M VND + telco | about 1.4M VND + telco |
| Approx. total, hybrid (B) | about 5-10M VND (190-380 USD) | about 23-28M VND (0.9-1.1k USD) | about 76-84M VND (2.9-3.2k USD) |
| Approx. total, all-frontier (A) | about 5-12M VND | about 51-87M VND | about 187-320M VND |

- Capacity check for config C: 20,000 requests/day x 900 output tokens = 18M output tokens/day, i.e. about 210 tokens/s sustained and several times that at peak. A single consumer GPU at 60-140 tokens/s single-stream cannot carry this without batching; plan 2-4 GPUs, a smaller model, or spill-over to a cloud small model.
- Sensitivities: (1) retries/agent loops multiply tokens 2-5x; (2) long Vietnamese voice calls (3 min instead of 45 s) quadruple STT cost but STT stays small; (3) image/video-heavy mixes raise input tokens, still cents per request on small models; (4) SMS share is the biggest lever on total cost.
- Caching caveat: prompt caching only applies above a model-dependent minimum prefix length, so the 800-1,500-token static prompts assumed here may not cache unless the steps share one longer common prefix; treat the "with caching" row as a best case.
- Per-request framing for the pitch: hybrid AI processing is about 130-270 VND per rescue request — less than one brandname SMS (650-900 VND).

### Gaps
- Token counts are estimates, not measurements; the team should log real `usage` from 100 sample requests and replace the table.
- No public VND prices for brandname SMS per carrier, telco voice termination, or Vietnamese LLM APIs, so those rows are indicative.
- Staff/operations cost (on-call engineers, human dispatchers reviewing AI output) is excluded; so is the security-level assessment/pen-test cost a government deployment would need.
- Goong volume-tier arithmetic at 400,000 calls/month is approximate (tier boundaries per API vs per account not clarified on the page).

## 8. Demo resilience: caching, offline operation and a "disaster replay simulator"

### Takeaway
Everything the 12 Dec demo touches can be made local: map tiles (PMTiles extract served from the laptop), geocodes and routes (pre-computed), environmental data (cached JSON of a historical event), model calls (cached responses plus a small local model and PhoWhisper), and channel traffic (recorded webhook payloads replayed against the local server, or a long-polling bot over a phone hotspot). A replay simulator that re-emits a historical flood's timeline at accelerated speed doubles as the evaluation harness for time-to-triage and duplicate reduction.

### Cited Findings
- PMTiles extracts are cut with `pmtiles extract` by bounding box, sized with `--maxzoom` and previewed with `--dry-run`; a remote PMTiles file still needs HTTP range requests, so offline use means bundling/serving the file locally — [Protomaps getting started](https://docs.protomaps.com/guide/getting-started), [MapLibre Flutter PMTiles docs](https://maplibre.org/flutter-maplibre-gl/advanced/pmtiles/)
- Zalo Bot Platform supports long polling (`getUpdates`, 30 s default) as an alternative to webhooks, and a `testWebhook` method that reports status code and latency; a webhook needs a publicly reachable HTTPS URL with a secret token — [Zalo Bot Platform docs mirror](https://context7.com/websites/bot_zaloplatforms/llms.txt?tokens=10000)
- Zalo OA delivers events by HTTP request to a registered webhook URL (so a live OA demo needs inbound internet/tunnel) — [Zalo webhook overview](https://developers.zalo.me/docs/official-account/webhook/tong-quan)
- Gemini 4 Argon is deprecated and re-routes to Carbon after 15 Dec 2026, and Gemini 3.8/3.6 Flash prices change on 1 Jan 2027 — model IDs and prices can shift between the two demo dates — [Gemini API pricing](https://aistudio.google.com/docs/pricing)
- Free tiers that can run out mid-demo: Goong 5 requests/second and 30,000 requests/month; VietMap trial 500 requests/day; Nominatim 1 request/second; Open-Meteo 10,000 calls/day; Gemini free-tier quotas are per project and model-specific — [Goong pricing](https://goong.io/pricing-plans/), [VietMap usage limits](https://maps.vietmap.vn/docs/map-api/console/usage-limitation/), [Nominatim policy](https://operations.osmfoundation.org/policies/nominatim/), [Open-Meteo pricing](https://open-meteo.com/en/pricing), [Gemini rate limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- Historical events with public timelines and flood extents suitable for replay: Yagi Sep 2024 (EMSR754), northern floods Oct 2025 (EMSR844), central floods Oct-Nov 2025 (EMSR848, 38 maps); NCHMF bulletins are archived as dated PDFs — [EMSR754](https://mapping.emergency.copernicus.eu/activations/EMSR754), [EMSR844](https://mapping.emergency.copernicus.eu/news/flood-in-viet-nam-emsr844/), [EMSR848](https://mapping.emergency.copernicus.eu/news/flood-in-central-viet-nam-emsr848/), [NCHMF bulletin example](https://kttv.gov.vn//upload/thuyvan2/2025/11/23/dbqg_lqsl_20251123_1720.pdf)
- The Oct 2025 volunteer map polled social posts about every ten minutes — a realistic ingestion cadence to mimic (search summary) — [Viet Nam News](https://vietnamnews.vn/society/1727142/vietnamese-developers-turn-data-into-hope-by-with-real-time-flood-rescue-map.html)

### Inferences
- Cache / pre-compute checklist: (1) PMTiles basemap for the demo province + fonts/sprites/style JSON served from localhost; (2) geocode results and route GeoJSON for every scripted address; (3) environmental snapshot (rain grid, river levels, flood polygons) stored as files keyed by simulated time; (4) a response cache keyed by hash(prompt + input) so each scripted request returns the previously generated model output instantly, with a visible "cached/live" badge to stay honest; (5) pre-transcribed audio with the original clips playable in the UI; (6) all JS/CSS vendored, no CDN.
- Three operating modes behind one switch: ONLINE (cloud model + live APIs), DEGRADED (cloud model via phone hotspot, local tiles, cached data), OFFLINE (local 4-8B model through Ollama/llama.cpp, PhoWhisper, cache). Rehearse OFFLINE with Wi-Fi physically disabled; demonstrate the automatic fallback as a feature ("works when the network is down during a storm").
- Recorded webhook replay: capture real Zalo/Messenger/Telegram webhook JSON once at home, store with timestamps, and replay through the same HTTP handler locally; this proves the integration without depending on the hall network. Keep one live path (a long-polling bot on a 4G hotspot) for a judge to send a message.
- Disaster replay simulator design: an event file (JSONL) of {t_offset, channel, text/audio/image ref, true location, true urgency, household ID, duplicate-cluster ID} + an environment file of {t_offset, layer, values}; a clock that runs at 1x-600x; injectors that post events to the intake endpoints; and a scorer that compares system output with the labels. Build the file from a real event's timeline (section 4) with synthetic/paraphrased messages.
- Metrics the simulator should emit: time from arrival to structured triage (median, p90), urgency agreement with labels, location error in metres, duplicate-cluster precision/recall and the reduction in dispatcher queue length, share of requests auto-verified vs flagged, and throughput at 5,000 and 20,000 requests/day equivalents.
- Three-day priority order: offline map + cached scripted scenario first, replay simulator second, live channel last.

### Gaps
- Size and build time of the PMTiles extract, and the actual tokens/s of the team's laptop, must be measured.
- Whether the venue blocks hotspots or inbound tunnels is unknown.
- No ready-made open-source "disaster replay" dataset for Vietnam was found; the team must author the event file.

## 9. Benchmarks to quote for value (human triage time, call overload, duplicates)

### Takeaway
The quotable baselines are: emergency call standards of 10-15 s to answer and 60 s to process (met only 40-50% of the time in a US study, average 78 s); HCMC's 115 centre saturating at about 2,000 calls/day during heavy rain in Sep 2025; and Houston's 911 taking roughly 8x its normal daily volume during Hurricane Harvey with many calls never answered. No Vietnamese statistics on flood-rescue dispatch delay or duplicate rates were found, so the team should measure "time to triage" and "duplicate reduction" on its own replay set against a timed human baseline.

### Cited Findings
- NFPA 1225 (2022): answer emergency calls within 10 seconds 90% of the time and process them within 60 seconds 90% of the time; an NFPA-funded study found centres met the minimum processing standard only 40-50% of the time, with an average processing time of 1 minute 18 seconds and 90th-percentile times more than double the recommended figure (search summary) — [NFPA Journal, Fall 2023](https://nxtbook.com/nxtbooks/nfpa/journal_2023fall/index.php?startid=33)
- NENA's call-answering standard is summarised as 90% of calls within 15 seconds and 95% within 20 seconds (which figure is current should be checked in the standard) — [NENA-STA-020.2-2026](https://cdn.ymaws.com/www.nena.org/resource/resmgr/standards/standards1/NENA-STA-020.2-2026_911CallP.pdf)
- HCMC 115 emergency centre, 14-22 Sep 2025 (prolonged heavy rain): 15,684 calls, on average more than 1,740 per day (nearly 16% above the prior average); 2,003 calls on 19 Sep, the first day above 2,000; more than 1,400 calls showed emergency signs; 1,242 ambulance dispatches in 9 days (about 138/day); the centre asked the public to keep calls short to free lines — [Tiền Phong](https://tienphong.vn/mua-lon-keo-dai-cap-cuu-115-tphcm-chay-may-post1879445.tpo)
- Hurricane Harvey (Houston, 2017): the 911 system normally handles about 8,000-9,000 calls a day; more than 56,000 calls arrived in a 17-hour stretch and about 75,000 had been processed by Monday night, not counting thousands that never reached the front of the queue; a main Harris County call centre lost power and calls were rerouted; Facebook and Twitter became de facto channels for thousands of stranded people (search summary) — [CBS News](https://www.cbsnews.com/news/harvey-emergency-systems-overwhelmed-by-rescue-calls-in-houston), [ABC13](https://abc13.com/post/911-call-center-lost-power-during-floods/2380424/), [NPR](https://www.npr.org/transcripts/546831780)
- Vietnam, Nov 2025: thousands of online rescue pleas were still outstanding from eastern Dak Lak on the morning of 20 Nov; 67,717 houses flooded by 21 Nov (search summary) — [VTC News](https://vtcnews.vn/truc-tiep-nguy-cap-mua-van-roi-nuoc-van-dang-nhieu-noi-khong-con-thay-mai-nha-ar988361.html)
- Vietnam, Oct 2025: a volunteer rescue map reached 3,000 users in under a day and 27,000 by the end of its second day — evidence of unmet demand for a consolidated request picture — [VnExpress International](https://e.vnexpress.net/news/tech/vietnam-innovation/it-engineers-develop-real-time-rescue-map-for-flood-hit-regions-in-4-hours-4949301.html), [Viet Nam News](https://vietnamnews.vn/society/1727142/vietnamese-developers-turn-data-into-hope-by-with-real-time-flood-rescue-map.html)
- In a Harvey/Sandy tweet dataset only about 7% of messages were urgent (search summary; paper not opened) — [NSF public access repository](https://par.nsf.gov/servlets/purl/10207869)

### Inferences
- Staffing arithmetic to quote (clearly labelled as an estimate): at the 78-second average processing time, 20,000 requests/day need about 433 operator-hours per day, i.e. roughly 54 full 8-hour shifts at 100% utilisation (5,000/day: about 108 hours, 14 shifts) — before any deduplication. An AI first pass at 5-30 s per request running in parallel turns this into review of the top-priority subset.
- Surge ratio to quote: HCMC 115 strained at about 1.16x normal load (2,000 calls/day); Harvey produced about 8x normal 911 volume. The pilot design range of 5,000-20,000 requests/day for 5 days sits between "a busy 115 centre x 3-10" and Harvey-scale.
- Suggested evaluation protocol: time 3-5 volunteers triaging 100 replayed requests by hand (spreadsheet + map) to get a local human baseline; run the same 100 through the system; report median and p90 time-to-triage, urgency agreement, location error and duplicate clusters found. Present the human baseline as "our measured baseline, n=..." rather than borrowing foreign numbers.
- Duplicate reduction should be reported as (requests in) vs (distinct incidents out) on a set with labelled clusters, plus precision (wrong merges are dangerous: two households merged into one).

### Gaps
- No published Vietnamese figures for 112/113/114/115 call-processing time, abandonment rate, or flood-rescue dispatch delay were found; 112 call statistics since its Sep 2025 launch were not found.
- No measured duplicate/stale-request rates from the 2024-2025 Vietnamese volunteer rescue maps were found.
- No peer-reviewed number for human triage time of social-media rescue posts was found in this session.
- The NFPA and Harvey figures are US-specific and come from search summaries/news; verify wording against the originals before putting them on a slide.
