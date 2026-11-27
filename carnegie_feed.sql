-- Create Andrew Carnegie, "The Gospel of Wealth" feed
-- Steps:
--   1. python extract_carnegie.py                   -> carnegie_clean.json (6 posts)
--   2. python backstack.py upload carnegie_clean.json -s carnegie-gospel-of-wealth \
--        -n "The Gospel of Wealth" \
--        -u "https://media.carnegie.org/filer_public/0a/e1/0ae166c5-fca3-4adf-82a7-74c0534cd8de/gospel_of_wealth_2017.pdf" \
--        -a "Andrew Carnegie"
--   3. Run this SQL (blog description + feeds row); `upload` never writes either.

INSERT INTO blogs (slug, name, author, url, description, post_count, is_active)
VALUES (
    'carnegie-gospel-of-wealth',
    'The Gospel of Wealth',
    'Andrew Carnegie',
    'https://media.carnegie.org/filer_public/0a/e1/0ae166c5-fca3-4adf-82a7-74c0534cd8de/gospel_of_wealth_2017.pdf',
    'Andrew Carnegie''s two 1889 articles from The North American Review. In "Wealth" the steel magnate accepts the law of competition and the great fortunes it throws into a few hands, and asks what those few should do with them: not leave them to their children, nor bequeath them at death, but give them away in their own lifetimes as trustees for the community — for "the man who dies thus rich dies disgraced." In "The Best Fields for Philanthropy" he answers his critics and ranks the uses a millionaire should choose, from universities and free libraries to parks, concert halls, swimming baths and churches. 6 readings from the Carnegie Corporation''s 2017 edition; its endnotes are omitted.',
    6,
    true
)
ON CONFLICT (slug) DO UPDATE SET
    name = EXCLUDED.name,
    author = EXCLUDED.author,
    url = EXCLUDED.url,
    description = EXCLUDED.description,
    post_count = EXCLUDED.post_count,
    updated_at = NOW();

INSERT INTO feeds (blog_id, name, slug, description, source_url, is_active)
SELECT b.id,
       'The Gospel of Wealth',
       'carnegie-gospel-of-wealth',
       b.description,
       b.url,
       true
FROM blogs b WHERE b.slug = 'carnegie-gospel-of-wealth'
ON CONFLICT (slug) DO UPDATE SET
    description = EXCLUDED.description,
    source_url = EXCLUDED.source_url,
    is_active = EXCLUDED.is_active;
