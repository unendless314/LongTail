Last login: Thu Sep 18 14:59:45 on ttys001
linchunchiao@LinChunChiaodeMac-mini phase16-url-collection % python3 scripts/init_db.py --db db/rss.db --config-dir .
🚀 Phase 16 Database Initialization
Database: db/rss.db
Config directory: .
Schema file: scripts/schema.sql
Reading schema from: scripts/schema.sql
Initializing database: db/rss.db
Error creating database schema: table categories already exists
linchunchiao@LinChunChiaodeMac-mini phase16-url-collection % python3 scripts/init_db.py                              
🚀 Phase 16 Database Initialization
Database: db/rss.db
Config directory: config
Schema file: scripts/schema.sql
Reading schema from: scripts/schema.sql
Initializing database: db/rss.db
✅ Database schema created successfully
✅ Loaded 7 categories from config/categories.yaml
✅ Loaded 611 sources from config/rss-sources.yaml
✅ Inserted/updated 7 categories
✅ Inserted/updated 611 sources

📊 Verifying database: db/rss.db
✅ Tables found: categories, sources, urls
✅ Foreign key constraints OK
✅ categories: 7 records
✅ sources: 611 records

🎉 Database initialization completed successfully!
Database ready at: db/rss.db
linchunchiao@LinChunChiaodeMac-mini phase16-url-collection % python3 main.py
2025-09-18 20:00:40 - phase16.main - INFO - 🔧 Logging system initialized - Level: INFO
2025-09-18 20:00:40 - phase16.main - INFO - 📁 Log directory: /Users/linchunchiao/Documents/LongTail/phase16-url-collection/logs
2025-09-18 20:00:40 - phase16.main - INFO - 🐛 Debug mode: disabled
2025-09-18 20:00:40 - phase16.main - INFO - 🚀 Starting Phase 16 URL Collection Pipeline - NORMAL MODE |  | 
2025-09-18 20:00:40 - phase16.main - INFO - Database: db/rss.db |  | 
2025-09-18 20:00:40 - phase16.main - INFO - Config directory: config |  | 
2025-09-18 20:00:40 - phase16.main - INFO - Concurrency per category: 1 |  | 
2025-09-18 20:00:40 - phase16.main - INFO - HTTP timeout: 30s |  | 
2025-09-18 20:00:40 - phase16.main - INFO - Debug mode: disabled |  | 
2025-09-18 20:00:40 - phase16.main - INFO - 📋 Loading configuration... |  | 
✅ Loaded 7 valid categories
✅ Loaded 611 valid sources

📊 Configuration Summary:
  Database: db/rss.db
  Config dir: config
  Log level: INFO
  Categories: 7 total, 7 enabled
  Sources: 611 total, 611 enabled
  Concurrency per category: 1
  HTTP timeout: 30s
  Max retries: 3
2025-09-18 20:00:40 - phase16.main - INFO - 🗄️  Initializing database... |  | 
2025-09-18 20:00:40 - phase16.main - INFO - 🔍 Initializing health manager... |  | 
Warning: Invalid html_url 'http:///zh-Hans' for source 197, setting to None
2025-09-18 20:00:40 - phase16.main - INFO - 📊 Grouping sources by category... |  | 
Warning: Invalid html_url 'http:///zh-Hans' for source 197, setting to None
2025-09-18 20:00:40 - phase16.main - INFO - Health filtering: 611 sources enabled for processing |  | 
2025-09-18 20:00:40 - phase16.main - INFO - 🌐 Initializing RSS fetcher... |  | 
2025-09-18 20:00:40 - phase16.main - INFO - 🔄 Starting parallel RSS fetching with health monitoring... |  | 
Source 1 client error: Cannot connect to host blog.0xproject.com:443 ssl:default [nodename nor servname provided, or not known]
Source 372 client error: Cannot connect to host www.getrevue.co:443 ssl:default [nodename nor servname provided, or not known]
Source 1 client error: Cannot connect to host blog.0xproject.com:443 ssl:default [nodename nor servname provided, or not known]
Source 372 client error: Cannot connect to host www.getrevue.co:443 ssl:default [nodename nor servname provided, or not known]
Source 1 client error: Cannot connect to host blog.0xproject.com:443 ssl:default [nodename nor servname provided, or not known]
Source 551 HTTP error 404: <!DOCTYPE html>
<html lang="en" class="" data-mode-container>


<head>
    <meta http-equiv="Content-Security-Policy" content="upgrade-insecure-requests">
    <meta charset="utf-8">
    <meta http-equ
Source 551 fetch failed with non-retryable error: status=404, attempt=1
Source 372 client error: Cannot connect to host www.getrevue.co:443 ssl:default [nodename nor servname provided, or not known]
Source 554 feed parsing warning: <unknown>:2:0: syntax error
Source 1 client error: Cannot connect to host blog.0xproject.com:443 ssl:default [nodename nor servname provided, or not known]
Source 1 fetch failed with non-retryable error: status=None, attempt=4
Source 365 client error: Cannot connect to host news.ethereum.cn:443 ssl:default [nodename nor servname provided, or not known]
Source 2 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 2 fetch failed with non-retryable error: status=404, attempt=1
Source 372 client error: Cannot connect to host www.getrevue.co:443 ssl:default [nodename nor servname provided, or not known]
Source 372 fetch failed with non-retryable error: status=None, attempt=4
Source 365 client error: Cannot connect to host news.ethereum.cn:443 ssl:default [nodename nor servname provided, or not known]
Source 4 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 4 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 365 client error: Cannot connect to host news.ethereum.cn:443 ssl:default [nodename nor servname provided, or not known]
Source 4 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 375 client error: 0, message='', url='https://tim.submirror.xyz/'
Source 561 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 365 client error: Cannot connect to host news.ethereum.cn:443 ssl:default [nodename nor servname provided, or not known]
Source 365 fetch failed with non-retryable error: status=None, attempt=4
Source 561 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 4 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::8s56m-1758196860933-55cb32d68786
Source 4 fetch failed with non-retryable error: status=429, attempt=4
Source 368 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 368 fetch failed with non-retryable error: status=404, attempt=1
Source 561 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::rnnk5-1758196862229-566b1c79323f
Source 375 client error: 0, message='', url='https://tim.submirror.xyz/'
Source 370 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::qf8rg-1758196863456-a01906912418
Source 370 HTTP error 403: Forbidden

Forbidden
1758196864-wJshndtmxylWV8ZXeKtkxJV9gAwlPZwr
Source 370 fetch failed with non-retryable error: status=403, attempt=2
Source 12 client error: Cannot connect to host blog.alphafinance.io:443 ssl:default [nodename nor servname provided, or not known]
Source 12 client error: Cannot connect to host blog.alphafinance.io:443 ssl:default [nodename nor servname provided, or not known]
Source 561 HTTP error 403: Forbidden

Forbidden
1758196866-o60C4nwSlnkl3CugUAmBaCK5wNLteRmB
Source 561 fetch failed with non-retryable error: status=403, attempt=4
Source 562 feed parsing warning: <unknown>:553:14: mismatched tag
Source 12 client error: Cannot connect to host blog.alphafinance.io:443 ssl:default [nodename nor servname provided, or not known]
Source 567 HTTP error 403: Forbidden

Forbidden
1758196869-o60C4nwSlnkl3CugUAmBaCK5wNLteRmB
Source 567 fetch failed with non-retryable error: status=403, attempt=1
Source 375 client error: 0, message='', url='https://tim.submirror.xyz/'
Source 568 HTTP error 403: Forbidden

Forbidden
1758196869-o60C4nwSlnkl3CugUAmBaCK5wNLteRmB
Source 568 fetch failed with non-retryable error: status=403, attempt=1
Source 570 HTTP error 404: <!doctype html>
<!-- ✨ Built with Framer • https://www.framer.com/ -->
<html lang="en-US">
<head>
    <meta charset="utf-8">
    
    
    
    <!-- Start of headStart -->
    <meta http-equi
Source 570 fetch failed with non-retryable error: status=404, attempt=1
Source 571 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::qx9p9-1758196870780-834b9e19f6b5
Source 571 HTTP error 403: Forbidden

Forbidden
1758196872-vxpxoz8XHXJaXhyRYk9kJFYJJHsPZLYv
Source 571 fetch failed with non-retryable error: status=403, attempt=2
Source 12 client error: Cannot connect to host blog.alphafinance.io:443 ssl:default [nodename nor servname provided, or not known]
Source 12 fetch failed with non-retryable error: status=None, attempt=4
Source 573 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::z4rxv-1758196873199-703e2e34a97b
Source 573 HTTP error 403: Forbidden

Forbidden
1758196874-fGUSbaUa2wf3y8o1p38lPVC2etPUnCCb
Source 573 fetch failed with non-retryable error: status=403, attempt=2
Source 375 client error: 0, message='', url='https://tim.submirror.xyz/'
Source 375 fetch failed with non-retryable error: status=None, attempt=4
Source 578 HTTP error 404: <!DOCTYPE html><!-- Last Published: Mon Sep 15 2025 12:03:47 GMT+0000 (Coordinated Universal Time) --><html data-wf-domain="nakamoto.com" data-wf-page="6814d1041e248b4148a594db" data-wf-site="6814d103
Source 578 fetch failed with non-retryable error: status=404, attempt=1
Source 22 HTTP error 404: <!doctype html>
<!-- ✨ Built with Framer • https://www.framer.com/ -->
<html lang="en">
<head>
    <meta charset="utf-8">
    
    
    
    <script>try{if(localStorage.get("__framer_force_sho
Source 22 fetch failed with non-retryable error: status=404, attempt=1
Source 379 client error: Cannot connect to host submirror.xyz:443 ssl:default [nodename nor servname provided, or not known]
Source 379 client error: Cannot connect to host submirror.xyz:443 ssl:default [nodename nor servname provided, or not known]
Source 602 request timeout
Source 26 HTTP error 404: <!DOCTYPE html><html><head><meta charSet="utf-8"/><meta http-equiv="x-ua-compatible" content="ie=edge"/><meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no"/><meta nam
Source 26 fetch failed with non-retryable error: status=404, attempt=1
Source 379 client error: Cannot connect to host submirror.xyz:443 ssl:default [nodename nor servname provided, or not known]
Source 582 HTTP error 404: <!DOCTYPE html><html lang="en"><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width"/><title>Not Found - Paradigm</title><meta name="description" content="Paradigm is a resea
Source 582 fetch failed with non-retryable error: status=404, attempt=1
Source 35 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 584 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::b2j4q-1758196888477-6edfaf691d68
Source 379 client error: Cannot connect to host submirror.xyz:443 ssl:default [nodename nor servname provided, or not known]
Source 379 fetch failed with non-retryable error: status=None, attempt=4
Source 35 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 584 HTTP error 403: Forbidden

Forbidden
1758196890-ywWDL77wdLmXYCxO2N1f7X7BjZGxMQ1F
Source 584 fetch failed with non-retryable error: status=403, attempt=2
Source 381 client error: Cannot connect to host submirror.xyz:443 ssl:default [nodename nor servname provided, or not known]
Source 381 client error: Cannot connect to host submirror.xyz:443 ssl:default [nodename nor servname provided, or not known]
Source 35 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 381 client error: Cannot connect to host submirror.xyz:443 ssl:default [nodename nor servname provided, or not known]
Source 476 HTTP error 404: Not Found
Source 476 fetch failed with non-retryable error: status=404, attempt=1
Source 592 feed parsing warning: <unknown>:2:3596: not well-formed (invalid token)
Source 381 client error: Cannot connect to host submirror.xyz:443 ssl:default [nodename nor servname provided, or not known]
Source 381 fetch failed with non-retryable error: status=None, attempt=4
Source 597 client error: Cannot connect to host vitalik.ca:443 ssl:default [nodename nor servname provided, or not known]
Source 597 client error: Cannot connect to host vitalik.ca:443 ssl:default [nodename nor servname provided, or not known]
Source 389 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::sfdkv-1758196905722-a93056c039a8
Source 597 client error: Cannot connect to host vitalik.ca:443 ssl:default [nodename nor servname provided, or not known]
Source 389 HTTP error 403: Forbidden

Forbidden
1758196907-YnfHhU2wpovsLoJRn9HzB1phCOe42rVa
Source 389 fetch failed with non-retryable error: status=403, attempt=2
Source 391 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::ctqpp-1758196909149-63981ec630a0
Source 597 client error: Cannot connect to host vitalik.ca:443 ssl:default [nodename nor servname provided, or not known]
Source 597 fetch failed with non-retryable error: status=None, attempt=4
Source 391 HTTP error 403: Forbidden

Forbidden
1758196910-GwcwndSGNm8GVMlt6ug0WsieJ2FLXY6F
Source 391 fetch failed with non-retryable error: status=403, attempt=2
Source 393 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 393 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 609 feed parsing warning: <unknown>:3:0: XML or text declaration not at start of entity
Source 393 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 510 HTTP error 404: Not Found
Source 510 fetch failed with non-retryable error: status=404, attempt=1
Source 393 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 393 fetch failed with non-retryable error: status=429, attempt=4
Source 59 HTTP error 404: <!DOCTYPE html>
<html lang="en-US" class='kubio-theme'>
<head>
	<meta charset="UTF-8">
	<meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />			<style id="--colo
Source 59 fetch failed with non-retryable error: status=404, attempt=1
Source 394 client error: Cannot connect to host proofofwork.news:443 ssl:default [nodename nor servname provided, or not known]
Source 394 client error: Cannot connect to host proofofwork.news:443 ssl:default [nodename nor servname provided, or not known]
Source 517 HTTP error 404: Not Found
Source 517 fetch failed with non-retryable error: status=404, attempt=1
Source 60 feed parsing warning: <unknown>:2:5686: not well-formed (invalid token)
Source 394 client error: Cannot connect to host proofofwork.news:443 ssl:default [nodename nor servname provided, or not known]
Source 394 client error: Cannot connect to host proofofwork.news:443 ssl:default [nodename nor servname provided, or not known]
Source 394 fetch failed with non-retryable error: status=None, attempt=4
Source 529 HTTP error 404: Not Found
Source 529 fetch failed with non-retryable error: status=404, attempt=1
Source 68 HTTP error 404: <!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">

    <script src="/static-assets/js/ie-shims.js"></script>

    

    <meta name="robots" content="noindex, nofollow" />
    <meta na
Source 68 fetch failed with non-retryable error: status=404, attempt=1
Source 75 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 75 fetch failed with non-retryable error: status=404, attempt=1
Source 77 HTTP error 403: Forbidden

Forbidden
1758196942-0lXQvceqdpLk7TQr5sKk2QUPwKqI5okj
Source 77 fetch failed with non-retryable error: status=403, attempt=1
Source 82 HTTP error 404: <!DOCTYPE html>
<html lang="en-US">
<head>
	<meta charset="UTF-8">
	<meta name='robots' content='noindex, follow' />
	<style>img:is([sizes="auto" i], [sizes^="auto," i]) { contain-intrinsic-size: 3000
Source 82 fetch failed with non-retryable error: status=404, attempt=1
Source 83 HTTP error 404: <!DOCTYPE html><!-- Last Published: Wed Sep 17 2025 12:01:39 GMT+0000 (Coordinated Universal Time) --><html data-wf-domain="www.circle.com" data-wf-page="67116d0daddc92483c812f11" data-wf-site="67116d
Source 83 fetch failed with non-retryable error: status=404, attempt=1
Source 84 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 84 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::gf7rc-1758196949079-8cc52eae4a3a
Source 84 HTTP error 403: Forbidden

Forbidden
1758196951-GI6XpzEG3Zg9laBHuZ51prvsgWJ6W6Dw
Source 84 fetch failed with non-retryable error: status=403, attempt=3
Source 91 HTTP error 502: <!DOCTYPE html>
<!--[if lt IE 7]> <html class="no-js ie6 oldie" lang="en-US"> <![endif]-->
<!--[if IE 7]>    <html class="no-js ie7 oldie" lang="en-US"> <![endif]-->
<!--[if IE 8]>    <html class="no-
Source 91 HTTP error 502: <!DOCTYPE html>
<!--[if lt IE 7]> <html class="no-js ie6 oldie" lang="en-US"> <![endif]-->
<!--[if IE 7]>    <html class="no-js ie7 oldie" lang="en-US"> <![endif]-->
<!--[if IE 8]>    <html class="no-
Source 91 HTTP error 502: <!DOCTYPE html>
<!--[if lt IE 7]> <html class="no-js ie6 oldie" lang="en-US"> <![endif]-->
<!--[if IE 7]>    <html class="no-js ie7 oldie" lang="en-US"> <![endif]-->
<!--[if IE 8]>    <html class="no-
Source 91 HTTP error 502: <!DOCTYPE html>
<!--[if lt IE 7]> <html class="no-js ie6 oldie" lang="en-US"> <![endif]-->
<!--[if IE 7]>    <html class="no-js ie7 oldie" lang="en-US"> <![endif]-->
<!--[if IE 8]>    <html class="no-
Source 91 fetch failed with non-retryable error: status=502, attempt=4
Source 93 feed parsing warning: <unknown>:2:0: syntax error
Source 94 feed parsing warning: <unknown>:156:57: not well-formed (invalid token)
Source 96 HTTP error 403: <!DOCTYPE html>
<!--[if lt IE 7]> <html class="no-js ie6 oldie" lang="en-US"> <![endif]-->
<!--[if IE 7]>    <html class="no-js ie7 oldie" lang="en-US"> <![endif]-->
<!--[if IE 8]>    <html class="no-
Source 96 fetch failed with non-retryable error: status=403, attempt=1
Source 97 client error: Cannot connect to host blog.curve.finance:443 ssl:default [nodename nor servname provided, or not known]
Source 97 client error: Cannot connect to host blog.curve.finance:443 ssl:default [nodename nor servname provided, or not known]
Source 97 client error: Cannot connect to host blog.curve.finance:443 ssl:default [nodename nor servname provided, or not known]
Source 97 client error: Cannot connect to host blog.curve.finance:443 ssl:default [nodename nor servname provided, or not known]
Source 97 fetch failed with non-retryable error: status=None, attempt=4
Source 100 HTTP error 404: <!DOCTYPE html><html lang="en"><head><meta charSet="utf-8"/><meta http-equiv="x-ua-compatible" content="ie=edge"/><meta name="viewport" content="width=device-width, initial-scale=1, shrink-to-fit=no"/
Source 100 fetch failed with non-retryable error: status=404, attempt=1
Source 112 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 112 fetch failed with non-retryable error: status=404, attempt=1
Source 115 HTTP error 404: <!doctype html>
<html>
    <head>
        <meta charset="utf-8" />
        <meta http-equiv="x-ua-compatible" content="ie=edge" />
        <title>Domain error</title>
        <meta name="robots" conte
Source 115 fetch failed with non-retryable error: status=404, attempt=1
Source 119 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 120 client error: Cannot connect to host blog.enigma.co:80 ssl:default [nodename nor servname provided, or not known]
Source 120 client error: Cannot connect to host blog.enigma.co:80 ssl:default [nodename nor servname provided, or not known]
Source 120 client error: Cannot connect to host blog.enigma.co:80 ssl:default [nodename nor servname provided, or not known]
Source 120 client error: Cannot connect to host blog.enigma.co:80 ssl:default [nodename nor servname provided, or not known]
Source 120 fetch failed with non-retryable error: status=None, attempt=4
Source 121 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 121 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 121 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 121 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 121 fetch failed with non-retryable error: status=429, attempt=4
Source 128 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 128 fetch failed with non-retryable error: status=404, attempt=1
Source 133 client error: Cannot connect to host blog.ethereum.world:443 ssl:default [nodename nor servname provided, or not known]
Source 133 client error: Cannot connect to host blog.ethereum.world:443 ssl:default [nodename nor servname provided, or not known]
Source 133 client error: Cannot connect to host blog.ethereum.world:443 ssl:default [nodename nor servname provided, or not known]
Source 133 client error: Cannot connect to host blog.ethereum.world:443 ssl:default [nodename nor servname provided, or not known]
Source 133 fetch failed with non-retryable error: status=None, attempt=4
Source 134 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 134 fetch failed with non-retryable error: status=404, attempt=1
Source 137 feed parsing warning: <unknown>:2:2398: not well-formed (invalid token)
Source 139 HTTP error 404: The page could not be found

NOT_FOUND

hkg1::fs9zh-1758197063180-8b8e985fb765

Source 139 fetch failed with non-retryable error: status=404, attempt=1
Source 144 feed parsing warning: <unknown>:2:0: syntax error
Source 149 HTTP error 404: <!DOCTYPE html><!-- Last Published: Fri Sep 05 2025 18:10:26 GMT+0000 (Coordinated Universal Time) --><html data-wf-domain="www.forta.org" data-wf-page="66b772b5e94ee471082cc438" data-wf-site="66b772b
Source 149 fetch failed with non-retryable error: status=404, attempt=1
Source 151 feed parsing warning: <unknown>:111:16: not well-formed (invalid token)
Source 155 HTTP error 404: <!DOCTYPE html><!-- Last Published: Thu Jun 26 2025 17:48:30 GMT+0000 (Coordinated Universal Time) --><html data-wf-domain="www.gitcoin.co" data-wf-page="65e89dcef9900e3039de6f9e" data-wf-site="6433c5
Source 155 fetch failed with non-retryable error: status=404, attempt=1
Source 157 HTTP error 404: <!doctype html>
<!-- ✨ Built with Framer • https://www.framer.com/ -->
<html lang="en">
<head>
    <meta charset="utf-8">
    
    
    <script>try{if(localStorage.get("__framer_force_showing_e
Source 157 fetch failed with non-retryable error: status=404, attempt=1
Source 159 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 159 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 159 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 159 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 159 fetch failed with non-retryable error: status=429, attempt=4
Source 161 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 161 fetch failed with non-retryable error: status=404, attempt=1
Source 164 HTTP error 404: <!doctype html>
<html class="no-js" lang="en">
<head>
  <!-- Basic page needs ================================================== -->
  <meta charset="utf-8"><meta http-equiv="X-UA-Compatible" content=
Source 164 fetch failed with non-retryable error: status=404, attempt=1
Source 167 HTTP error 403: Forbidden

Forbidden
1758197111-CyBWgUo4z1oQkqeQgoJE0nOgsFNsGFfd
Source 167 fetch failed with non-retryable error: status=403, attempt=1
Source 168 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 168 fetch failed with non-retryable error: status=404, attempt=1
Source 169 feed parsing warning: <unknown>:2:2140: not well-formed (invalid token)
Source 170 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 170 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::gf7rc-1758197115412-df3d77f33b90
Source 170 HTTP error 403: Forbidden

Forbidden
1758197117-XctpVYjMlEVihAaptzWy3x42Q0c1VVHY
Source 170 fetch failed with non-retryable error: status=403, attempt=3
Source 173 HTTP error 404: <!doctype html><html><head>
    <meta charset="utf-8">
    <meta name="description" content="">
    <title></title>
    <meta name="viewport" content="width=device-width, initial-scale=1">

    
    <
Source 173 fetch failed with non-retryable error: status=404, attempt=1
Source 176 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 176 fetch failed with non-retryable error: status=404, attempt=1
Source 182 feed parsing warning: <unknown>:2:0: syntax error
Source 183 HTTP error 500: <!DOCTYPE html><html><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width"/><title>500: Internal Server Error</title><meta name="next-head-count" content="3"/><noscript data-
Source 183 HTTP error 500: <!DOCTYPE html><html><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width"/><title>500: Internal Server Error</title><meta name="next-head-count" content="3"/><noscript data-
Source 183 HTTP error 500: <!DOCTYPE html><html><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width"/><title>500: Internal Server Error</title><meta name="next-head-count" content="3"/><noscript data-
Source 183 HTTP error 500: <!DOCTYPE html><html><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width"/><title>500: Internal Server Error</title><meta name="next-head-count" content="3"/><noscript data-
Source 183 fetch failed with non-retryable error: status=500, attempt=4
Source 184 HTTP error 403: Forbidden

Forbidden
1758197162-GC4ilbLIWEhlbqkAKgRPaGAmbTOwMUDB
Source 184 fetch failed with non-retryable error: status=403, attempt=1
Source 196 HTTP error 403: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 196 fetch failed with non-retryable error: status=403, attempt=1
Source 197 client error: Cannot connect to host news.mask.io:443 ssl:default [nodename nor servname provided, or not known]
Source 197 client error: Cannot connect to host news.mask.io:443 ssl:default [nodename nor servname provided, or not known]
Source 197 client error: Cannot connect to host news.mask.io:443 ssl:default [nodename nor servname provided, or not known]
Source 197 client error: Cannot connect to host news.mask.io:443 ssl:default [nodename nor servname provided, or not known]
Source 197 fetch failed with non-retryable error: status=None, attempt=4
Source 200 HTTP error 404: <!doctype html>
<!-- ✨ Built with Framer • https://www.framer.com/ -->
<html lang="en">
<head>
    <meta charset="utf-8">
    
    
    <script>try{if(localStorage.get("__framer_force_showing_e
Source 200 fetch failed with non-retryable error: status=404, attempt=1
Source 204 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 204 fetch failed with non-retryable error: status=404, attempt=1
Source 209 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 209 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 209 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 209 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 209 fetch failed with non-retryable error: status=429, attempt=4
Source 212 HTTP error 403: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 212 fetch failed with non-retryable error: status=403, attempt=1
Source 216 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 216 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 216 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 218 request timeout
Source 218 request timeout
Source 218 request timeout
Source 218 request timeout
Source 218 fetch failed with non-retryable error: status=None, attempt=4
Source 226 HTTP error 404: <!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">

<meta http-equiv="X-UA-Compatible" content="IE=edge,chrome=1">

<title>404 page not found</title>
<script type="text/javascript">
    wi
Source 226 fetch failed with non-retryable error: status=404, attempt=1
Source 229 client error: Cannot connect to host blog.nomics.com:443 ssl:default [nodename nor servname provided, or not known]
Source 229 client error: Cannot connect to host blog.nomics.com:443 ssl:default [nodename nor servname provided, or not known]
Source 229 client error: Cannot connect to host blog.nomics.com:443 ssl:default [nodename nor servname provided, or not known]
Source 229 client error: Cannot connect to host blog.nomics.com:443 ssl:default [nodename nor servname provided, or not known]
Source 229 fetch failed with non-retryable error: status=None, attempt=4
Source 231 client error: Cannot connect to host blog.nucypher.com:443 ssl:default [nodename nor servname provided, or not known]
Source 231 client error: Cannot connect to host blog.nucypher.com:443 ssl:default [nodename nor servname provided, or not known]
Source 231 client error: Cannot connect to host blog.nucypher.com:443 ssl:default [nodename nor servname provided, or not known]
Source 231 client error: Cannot connect to host blog.nucypher.com:443 ssl:default [nodename nor servname provided, or not known]
Source 231 fetch failed with non-retryable error: status=None, attempt=4
Source 232 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 232 fetch failed with non-retryable error: status=404, attempt=1
Source 239 HTTP error 404: <!doctype html><html lang="en"><head>
    <meta charset="utf-8">
    <title>Error 404 | Page not found</title>
    
    <link rel="shortcut icon" href="https://www.openzeppelin.com/hubfs/openzeppelin-
Source 239 fetch failed with non-retryable error: status=404, attempt=1
Source 246 feed parsing warning: <unknown>:10:135: not well-formed (invalid token)
Source 252 client error: Cannot connect to host blog.pods.finance:443 ssl:default [nodename nor servname provided, or not known]
Source 252 client error: Cannot connect to host blog.pods.finance:443 ssl:default [nodename nor servname provided, or not known]
Source 252 client error: Cannot connect to host blog.pods.finance:443 ssl:default [nodename nor servname provided, or not known]
Source 252 client error: Cannot connect to host blog.pods.finance:443 ssl:default [nodename nor servname provided, or not known]
Source 252 fetch failed with non-retryable error: status=None, attempt=4
Source 253 HTTP error 404: <!DOCTYPE html><html lang="en"><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/><link rel="preload" href="/_next/static/media/4c9affa5bc8f420e-s.p.woff
Source 253 fetch failed with non-retryable error: status=404, attempt=1
Source 258 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 258 fetch failed with non-retryable error: status=404, attempt=1
Source 260 client error: Cannot connect to host www.propine.com:443 ssl:default [nodename nor servname provided, or not known]
Source 260 client error: Cannot connect to host www.propine.com:443 ssl:default [nodename nor servname provided, or not known]
Source 260 client error: Cannot connect to host www.propine.com:443 ssl:default [nodename nor servname provided, or not known]
Source 260 client error: Cannot connect to host www.propine.com:443 ssl:default [nodename nor servname provided, or not known]
Source 260 fetch failed with non-retryable error: status=None, attempt=4
Source 263 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 263 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 263 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 263 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 263 fetch failed with non-retryable error: status=429, attempt=4
Source 264 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 264 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::pwrtr-1758197417132-7d46fa959216
Source 264 HTTP error 403: Forbidden

Forbidden
1758197419-SS23qkCH5hAqMCxFlD1Nvjw2KvSYpCCv
Source 264 fetch failed with non-retryable error: status=403, attempt=3
Source 269 HTTP error 403: <!DOCTYPE html><html data-theme-accessible="true" data-feature-revolut9="true" data-feature-revolut10="true" data-theme="light" lang="en-GB"><head><style>/* wyw-in-js:GlobalStyle_1om1yrv.wyw.css */
@f
Source 269 fetch failed with non-retryable error: status=403, attempt=1
Source 271 HTTP error 404: <!DOCTYPE html><html lang="en-US"><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/><link rel="preload" href="/_next/static/media/bb3ef058b751a6ad-s.p.w
Source 271 fetch failed with non-retryable error: status=404, attempt=1
Source 273 HTTP error 404: <!doctype html>
<!-- ✨ Built with Framer • https://www.framer.com/ -->
<html lang="en">
<head>
    <meta charset="utf-8">
    
    
    <!-- Start of headStart -->
    <!-- Global site tag (gt
Source 273 fetch failed with non-retryable error: status=404, attempt=1
Source 275 feed parsing warning: <unknown>:7:2: mismatched tag
Source 278 HTTP error 403: Forbidden

Forbidden
1758197430-eTFTqTcoAnhxvMfoj7IPh3z7LHn5WhHz
Source 278 fetch failed with non-retryable error: status=403, attempt=1
Source 280 HTTP error 404: <!DOCTYPE html><html id="__next_error__"><head><meta charSet="utf-8"/><meta name="viewport" content="width=device-width, initial-scale=1"/><link rel="preload" as="script" fetchPriority="low" href="/_n
Source 280 fetch failed with non-retryable error: status=404, attempt=1
Source 282 client error: Cannot connect to host blog.simbachain.com:443 ssl:default [[SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)]
Source 282 client error: Cannot connect to host blog.simbachain.com:443 ssl:default [[SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)]
Source 282 client error: Cannot connect to host blog.simbachain.com:443 ssl:default [[SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)]
Source 282 client error: Cannot connect to host blog.simbachain.com:443 ssl:default [[SSL: SSLV3_ALERT_HANDSHAKE_FAILURE] sslv3 alert handshake failure (_ssl.c:1028)]
Source 282 fetch failed with non-retryable error: status=None, attempt=4
Source 283 client error: Cannot connect to host blog.sismo.io:443 ssl:default [nodename nor servname provided, or not known]
Source 283 client error: Cannot connect to host blog.sismo.io:443 ssl:default [nodename nor servname provided, or not known]
Source 283 client error: Cannot connect to host blog.sismo.io:443 ssl:default [nodename nor servname provided, or not known]
Source 283 client error: Cannot connect to host blog.sismo.io:443 ssl:default [nodename nor servname provided, or not known]
Source 283 fetch failed with non-retryable error: status=None, attempt=4
Source 284 HTTP error 404: <!DOCTYPE html><!-- Last Published: Wed Jul 30 2025 07:30:21 GMT+0000 (Coordinated Universal Time) --><html data-wf-domain="skale.space" data-wf-page="6553e8370fa297d74d0c44f4" data-wf-site="625c39b93
Source 284 fetch failed with non-retryable error: status=404, attempt=1
Source 285 request timeout
Source 285 request timeout
Source 285 request timeout
Source 285 request timeout
Source 285 fetch failed with non-retryable error: status=None, attempt=4
Source 286 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 286 fetch failed with non-retryable error: status=404, attempt=1
Source 289 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 289 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 289 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 289 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 289 fetch failed with non-retryable error: status=429, attempt=4
Source 290 HTTP error 404: <!DOCTYPE html><html lang="en"><head><meta charSet="utf-8"/><title>404 | Solidity Programming Language</title><meta name="title" content="404 | Solidity Programming Language"/><meta name="description"
Source 290 fetch failed with non-retryable error: status=404, attempt=1
Source 291 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 291 fetch failed with non-retryable error: status=404, attempt=1
Source 294 HTTP error 404: <!DOCTYPE html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <meta name="viewport" content="width=device-width, initial-scale=1.0" />
    <title>Page not found</title>
    <style>
      
Source 294 fetch failed with non-retryable error: status=404, attempt=1
Source 302 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 302 fetch failed with non-retryable error: status=404, attempt=1
Source 303 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 303 fetch failed with non-retryable error: status=404, attempt=1
Source 314 HTTP error 403: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 314 fetch failed with non-retryable error: status=403, attempt=1
Source 315 HTTP error 404: <!doctype html>
<!-- ✨ Built with Framer • https://www.framer.com/ -->
<html lang="en">
<head>
    <meta charset="utf-8">
    
    
    <script>try{if(localStorage.get("__framer_force_showing_e
Source 315 fetch failed with non-retryable error: status=404, attempt=1
Source 319 HTTP error 429: <!DOCTYPE html><html lang="en" data-astro-cid-nbv56vs3> <head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><meta name="theme-color" content="#000"><title>V
Source 319 HTTP error 429: Too Many Requests

Too Many Requests
hkg1::kpflr-1758197628529-75b39a1e6b17
Source 319 HTTP error 403: Forbidden

Forbidden
1758197630-At7WC9i55Q9GcrnUqgJrMeFcqLagGYqw
Source 319 fetch failed with non-retryable error: status=403, attempt=3
Source 320 HTTP error 404: <!doctype html>
<!-- ✨ Built with Framer • https://www.framer.com/ -->
<html lang="en">
<head>
    <meta charset="utf-8">
    
    
    <script>try{if(localStorage.get("__framer_force_showing_e
Source 320 fetch failed with non-retryable error: status=404, attempt=1
Source 321 client error: Cannot connect to host blog.rook.fi:443 ssl:True [SSLCertVerificationError: (1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)')]
Source 321 client error: Cannot connect to host blog.rook.fi:443 ssl:True [SSLCertVerificationError: (1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)')]
Source 321 client error: Cannot connect to host blog.rook.fi:443 ssl:True [SSLCertVerificationError: (1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)')]
Source 321 client error: Cannot connect to host blog.rook.fi:443 ssl:True [SSLCertVerificationError: (1, '[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: certificate has expired (_ssl.c:1028)')]
Source 321 fetch failed with non-retryable error: status=None, attempt=4
Source 333 HTTP error 404: <!DOCTYPE html><html lang="en"><head><meta charSet="UTF-8"/><meta content="IE=edge" http-equiv="X-UA-Compatible"/><meta content="width=device-width, initial-scale=1" name="viewport"/><meta content="tr
Source 333 fetch failed with non-retryable error: status=404, attempt=1
Source 335 HTTP error 403: Forbidden

Forbidden
1758197650-rh1tTFbHHEwzlAuJUN8CpCQtE2H635Bs
Source 335 fetch failed with non-retryable error: status=403, attempt=1
Source 338 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 338 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 338 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 338 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 338 fetch failed with non-retryable error: status=429, attempt=4
Source 339 HTTP error 429: <!DOCTYPE html><html lang="en-US"><head><title>Just a moment...</title><meta http-equiv="Content-Type" content="text/html; charset=UTF-8"><meta http-equiv="X-UA-Compatible" content="IE=Edge"><meta nam
Source 342 client error: 0, message='', url='http://walletconnect.submirror.xyz/'
Source 342 client error: 0, message='', url='http://walletconnect.submirror.xyz/'
Source 342 client error: 0, message='', url='http://walletconnect.submirror.xyz/'
Source 342 client error: 0, message='', url='http://walletconnect.submirror.xyz/'
Source 342 fetch failed with non-retryable error: status=None, attempt=4
Source 343 client error: Cannot connect to host blog.wasabiwallet.io:443 ssl:default [nodename nor servname provided, or not known]
Source 343 client error: Cannot connect to host blog.wasabiwallet.io:443 ssl:default [nodename nor servname provided, or not known]
Source 343 client error: Cannot connect to host blog.wasabiwallet.io:443 ssl:default [nodename nor servname provided, or not known]
Source 343 client error: Cannot connect to host blog.wasabiwallet.io:443 ssl:default [nodename nor servname provided, or not known]
Source 343 fetch failed with non-retryable error: status=None, attempt=4
Source 345 HTTP error 404: <!DOCTYPE html><html xmlns:cc="http://creativecommons.org/ns#"><head prefix="og: http://ogp.me/ns# fb: http://ogp.me/ns/fb# medium-com: http://ogp.me/ns/fb/medium-com#"><meta http-equiv="Content-Type"
Source 345 fetch failed with non-retryable error: status=404, attempt=1
Source 351 client error: Cannot connect to host blog.zeitgeist.pm:443 ssl:True [SSLCertVerificationError: (1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)")]
Source 351 client error: Cannot connect to host blog.zeitgeist.pm:443 ssl:True [SSLCertVerificationError: (1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)")]
Source 351 client error: Cannot connect to host blog.zeitgeist.pm:443 ssl:True [SSLCertVerificationError: (1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)")]
Source 351 client error: Cannot connect to host blog.zeitgeist.pm:443 ssl:True [SSLCertVerificationError: (1, "[SSL: CERTIFICATE_VERIFY_FAILED] certificate verify failed: Hostname mismatch, certificate is not valid for 'blog.zeitgeist.pm'. (_ssl.c:1028)")]
Source 351 fetch failed with non-retryable error: status=None, attempt=4
Source 352 HTTP error 403: <!DOCTYPE html>
<!--[if lt IE 7]> <html class="no-js ie6 oldie" lang="en-US"> <![endif]-->
<!--[if IE 7]>    <html class="no-js ie7 oldie" lang="en-US"> <![endif]-->
<!--[if IE 8]>    <html class="no-
Source 352 fetch failed with non-retryable error: status=403, attempt=1
2025-09-18 20:15:38 - phase16.main - INFO - 💾 Processing fetch results... |  | 
--- Logging error ---
Traceback (most recent call last):
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/main.py", line 443, in main
    stats = await process_fetch_results(
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        db, results_by_category, args.dry_run, metrics, health_manager
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/main.py", line 200, in process_fetch_results
    await health_manager.record_fetch_failure(
    ...<3 lines>...
    )
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/lib/source_health.py", line 224, in record_fetch_failure
    self.logger.log(log_level, f"❌ Recorded failure for source {source_id}: "
    ^^^^^^^^^^^^^^^
AttributeError: 'ContextLogger' object has no attribute 'log'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/handlers.py", line 79, in emit
    if self.shouldRollover(record):
       ~~~~~~~~~~~~~~~~~~~^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/handlers.py", line 203, in shouldRollover
    msg = "%s\n" % self.format(record)
                   ~~~~~~~~~~~^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/__init__.py", line 998, in format
    return fmt.format(record)
           ~~~~~~~~~~^^^^^^^^
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/lib/logging_config.py", line 46, in format
    return super().format(record)
           ~~~~~~~~~~~~~~^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/__init__.py", line 719, in format
    record.exc_text = self.formatException(record.exc_info)
                      ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/__init__.py", line 665, in formatException
    tb = ei[2]
         ~~^^^
TypeError: 'bool' object is not subscriptable
Call stack:
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/main.py", line 491, in <module>
    exit_code = asyncio.run(main())
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/runners.py", line 195, in run
    return runner.run(main)
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/runners.py", line 118, in run
    return self._loop.run_until_complete(task)
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/base_events.py", line 712, in run_until_complete
    self.run_forever()
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/base_events.py", line 683, in run_forever
    self._run_once()
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/base_events.py", line 2040, in _run_once
    handle._run()
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/events.py", line 89, in _run
    self._context.run(self._callback, *self._args)
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/main.py", line 484, in main
    logger.error(f"💥 Pipeline failed with error: {e}", exc_info=True)
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/lib/logging_config.py", line 152, in error
    self._log_with_context(logging.ERROR, msg, *args, **kwargs)
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/lib/logging_config.py", line 140, in _log_with_context
    self.logger.handle(record)
Message: "💥 Pipeline failed with error: 'ContextLogger' object has no attribute 'log' | "
Arguments: ()
--- Logging error ---
Traceback (most recent call last):
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/main.py", line 443, in main
    stats = await process_fetch_results(
            ^^^^^^^^^^^^^^^^^^^^^^^^^^^^
        db, results_by_category, args.dry_run, metrics, health_manager
        ^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^
    )
    ^
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/main.py", line 200, in process_fetch_results
    await health_manager.record_fetch_failure(
    ...<3 lines>...
    )
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/lib/source_health.py", line 224, in record_fetch_failure
    self.logger.log(log_level, f"❌ Recorded failure for source {source_id}: "
    ^^^^^^^^^^^^^^^
AttributeError: 'ContextLogger' object has no attribute 'log'

During handling of the above exception, another exception occurred:

Traceback (most recent call last):
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/__init__.py", line 1150, in emit
    msg = self.format(record)
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/__init__.py", line 998, in format
    return fmt.format(record)
           ~~~~~~~~~~^^^^^^^^
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/lib/logging_config.py", line 46, in format
    return super().format(record)
           ~~~~~~~~~~~~~~^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/__init__.py", line 719, in format
    record.exc_text = self.formatException(record.exc_info)
                      ~~~~~~~~~~~~~~~~~~~~^^^^^^^^^^^^^^^^^
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/logging/__init__.py", line 665, in formatException
    tb = ei[2]
         ~~^^^
TypeError: 'bool' object is not subscriptable
Call stack:
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/main.py", line 491, in <module>
    exit_code = asyncio.run(main())
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/runners.py", line 195, in run
    return runner.run(main)
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/runners.py", line 118, in run
    return self._loop.run_until_complete(task)
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/base_events.py", line 712, in run_until_complete
    self.run_forever()
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/base_events.py", line 683, in run_forever
    self._run_once()
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/base_events.py", line 2040, in _run_once
    handle._run()
  File "/Library/Frameworks/Python.framework/Versions/3.13/lib/python3.13/asyncio/events.py", line 89, in _run
    self._context.run(self._callback, *self._args)
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/main.py", line 484, in main
    logger.error(f"💥 Pipeline failed with error: {e}", exc_info=True)
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/lib/logging_config.py", line 152, in error
    self._log_with_context(logging.ERROR, msg, *args, **kwargs)
  File "/Users/linchunchiao/Documents/LongTail/phase16-url-collection/lib/logging_config.py", line 140, in _log_with_context
    self.logger.handle(record)
Message: "💥 Pipeline failed with error: 'ContextLogger' object has no attribute 'log' | "
Arguments: ()
linchunchiao@LinChunChiaodeMac-mini phase16-url-collection % 
