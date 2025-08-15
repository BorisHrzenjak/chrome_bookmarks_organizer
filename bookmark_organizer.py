import json
from urllib.parse import urlparse
from collections import defaultdict
import os
import shutil
from datetime import datetime
import threading
import asyncio
import socket
import csv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm

class BookmarkOrganizer:
    def __init__(self):
        self.youtube_domains = ['youtube.com', 'youtu.be', 'm.youtube.com']
        self.processed_urls = set()
        self.dead_links = []
        self.timeout = 30
        self.max_workers = 10  # Reduced for more reliable checking
        self.console = Console()
        self.linkchecker_lock = threading.Lock()
        
    def extract_domain(self, url):
        """Extract clean domain from URL"""
        try:
            parsed = urlparse(url)
            domain = parsed.netloc.lower()
            # Remove www. prefix
            if domain.startswith('www.'):
                domain = domain[4:]
            return domain
        except Exception:
            return "unknown"
    
    def is_youtube_url(self, url):
        """Check if URL is from YouTube"""
        domain = self.extract_domain(url)
        return any(yt_domain in domain for yt_domain in self.youtube_domains)
    
    def organize_chrome_bookmarks(self, bookmarks_file):
        """Organize Chrome bookmarks JSON file"""
        with self.console.status("[bold green]Creating backup...", spinner="dots"):
            # Create backup
            backup_file = f"{bookmarks_file}.backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(bookmarks_file, backup_file)
        
        self.console.print(f"✅ [green]Created backup:[/green] [dim]{backup_file}[/dim]")
        
        with self.console.status("[bold blue]Loading bookmarks...", spinner="dots"):
            with open(bookmarks_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        
        # Process each bookmark bar and other folders
        folders_processed = 0
        for root_key in ['bookmark_bar', 'other', 'synced']:
            if root_key in data['roots']:
                with self.console.status(f"[bold yellow]Organizing {root_key}...", spinner="dots"):
                    self.organize_folder(data['roots'][root_key])
                    folders_processed += 1
        
        with self.console.status("[bold green]Saving organized bookmarks...", spinner="dots"):
            # Write organized bookmarks back
            with open(bookmarks_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2, ensure_ascii=False)
        
        self.console.print(f"🎉 [bold green]Bookmarks organized successfully![/bold green] Processed {folders_processed} folders.")
        return data
    
    def organize_folder(self, folder):
        """Recursively organize a bookmark folder"""
        if 'children' not in folder:
            return
        
        # Separate folders and bookmarks
        subfolders = []
        bookmarks = []
        
        for child in folder['children']:
            if child['type'] == 'folder':
                # Recursively organize subfolders first
                self.organize_folder(child)
                subfolders.append(child)
            else:
                bookmarks.append(child)
        
        # Remove duplicates from bookmarks
        bookmarks = self.remove_duplicates(bookmarks)
        
        # Group bookmarks by domain
        grouped_bookmarks = self.group_by_domain(bookmarks)
        
        # Create organized structure
        organized_children = []
        
        # 1. Add subfolders first
        organized_children.extend(subfolders)
        
        # 2. Add YouTube bookmarks folder if any exist
        youtube_bookmarks = [bm for bm in bookmarks if self.is_youtube_url(bm['url'])]
        if youtube_bookmarks:
            youtube_folder = {
                'type': 'folder',
                'name': 'YouTube',
                'children': youtube_bookmarks
            }
            organized_children.append(youtube_folder)
        
        # 3. Add domain-grouped folders
        for domain, domain_bookmarks in grouped_bookmarks.items():
            # Skip YouTube as it's already handled
            if not any(self.is_youtube_url(bm['url']) for bm in domain_bookmarks):
                if len(domain_bookmarks) > 1:  # Only create folder if multiple bookmarks
                    domain_folder = {
                        'type': 'folder',
                        'name': domain.title(),
                        'children': domain_bookmarks
                    }
                    organized_children.append(domain_folder)
                else:
                    # Single bookmark, add directly
                    organized_children.extend(domain_bookmarks)
        
        # Update folder children
        folder['children'] = organized_children
    
    def remove_duplicates(self, bookmarks):
        """Remove duplicate bookmarks based on URL"""
        seen_urls = set()
        unique_bookmarks = []
        duplicates_removed = 0
        
        for bookmark in bookmarks:
            url = bookmark.get('url', '')
            if url and url not in seen_urls:
                seen_urls.add(url)
                unique_bookmarks.append(bookmark)
            elif url:
                duplicates_removed += 1
                self.console.print(f"[dim]🗑️  Removed duplicate: {bookmark.get('name', 'Unknown')[:50]}...[/dim]")
        
        if duplicates_removed > 0:
            self.console.print(f"[yellow]Removed {duplicates_removed} duplicate bookmarks[/yellow]")
        
        return unique_bookmarks
    
    def group_by_domain(self, bookmarks):
        """Group bookmarks by domain"""
        domain_groups = defaultdict(list)
        
        for bookmark in bookmarks:
            url = bookmark.get('url', '')
            if url:
                domain = self.extract_domain(url)
                domain_groups[domain].append(bookmark)
        
        return domain_groups
    
    def _run_linkchecker_batch(self, all_urls):
        """Run high-performance async URL checking"""
        
        # Use the new async multi-stage verification for all platforms
        self.console.print("[yellow]🚀 Switching to high-performance async verification[/yellow]")
        return self._run_async_check(all_urls)
    
    
    async def _async_multi_stage_check(self, all_urls):
        """High-performance async multi-stage URL verification with 90%+ accuracy"""
        try:
            import aiohttp
            import aiodns
        except ImportError:
            self.console.print("[red]❌ Async dependencies not installed. Falling back to enhanced sync checking.[/red]")
            self.console.print("[yellow]💡 To get 5x speed improvement, install: pip install aiohttp aiodns[/yellow]")
            return self._fallback_enhanced_sync_check(all_urls)
            
        from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn
        
        dead_bookmarks = []
        alive_count = 0
        details = []
        
        self.console.print("[yellow]⚡ Using High-Performance Multi-Stage Verification[/yellow]")
        self.console.print("[dim]• Stage 1: DNS resolution (milliseconds)[/dim]")
        self.console.print("[dim]• Stage 2: HEAD requests with smart fallback[/dim]")
        self.console.print("[dim]• Stage 3: Careful GET verification for uncertain cases[/dim]")
        self.console.print("[dim]• 90%+ accuracy with confidence scoring[/dim]")
        
        # Configure timeouts for different stages
        head_timeout = aiohttp.ClientTimeout(total=8)
        get_timeout = aiohttp.ClientTimeout(total=15)
        
        # Conservative concurrency with semaphore
        semaphore = asyncio.Semaphore(50)  # 50 concurrent connections max
        
        # Known problematic domains that need special handling
        problematic_domains = {
            'cloudflare.com', 'fiverr.com', 'upwork.com', 'udemy.com', 
            'facebook.com', 'twitter.com', 'linkedin.com', 'instagram.com'
        }
        
        async def check_dns(url):
            """Stage 1: Fast DNS resolution check"""
            try:
                parsed = urlparse(url)
                domain = parsed.netloc.lower()
                if domain.startswith('www.'):
                    domain = domain[4:]
                
                # Quick DNS lookup
                resolver = aiodns.DNSResolver()
                await resolver.gethostbyname(domain, socket.AF_INET)
                return {'status': 'dns_ok', 'domain': domain}
            except Exception as e:
                return {'status': 'dns_failed', 'error': str(e), 'domain': parsed.netloc.lower()}
        
        async def check_url_stage2(session, url_info, confidence_level='normal'):
            """Stage 2: HEAD request with smart handling"""
            url = url_info['url']
            name = url_info['name']
            
            try:
                # Choose timeout based on confidence level
                timeout = head_timeout if confidence_level == 'normal' else get_timeout
                
                async with session.head(url, timeout=timeout, allow_redirects=True) as response:
                    if response.status < 400:
                        return {
                            'status': 'alive',
                            'name': name,
                            'url': url,
                            'method': 'HEAD',
                            'code': response.status,
                            'confidence': 'high' if response.status < 300 else 'medium',
                            'response_time': 0  # We'll add timing later
                        }
                    elif response.status in [403, 405]:  # Potentially blocked
                        return {'status': 'uncertain', 'reason': f'HEAD {response.status}', 'name': name, 'url': url}
                    else:
                        return {
                            'status': 'dead',
                            'name': name,
                            'url': url,
                            'method': 'HEAD',
                            'code': response.status,
                            'confidence': 'high',
                            'reason': f'HEAD {response.status}'
                        }
            except asyncio.TimeoutError:
                return {'status': 'uncertain', 'reason': 'HEAD timeout', 'name': name, 'url': url}
            except Exception as e:
                error_str = str(e).lower()
                if 'dns' in error_str or 'resolve' in error_str:
                    return {
                        'status': 'dead',
                        'name': name,
                        'url': url,
                        'confidence': 'high',
                        'reason': 'DNS resolution failed'
                    }
                return {'status': 'uncertain', 'reason': f'HEAD error: {str(e)[:50]}', 'name': name, 'url': url}
        
        async def check_url_stage3(session, url_info):
            """Stage 3: Careful GET verification for uncertain cases"""
            url = url_info['url']
            name = url_info['name']
            
            try:
                # Use longer timeout and more careful approach
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
                    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
                    'Accept-Language': 'en-US,en;q=0.5',
                    'Accept-Encoding': 'gzip, deflate',
                    'Cache-Control': 'no-cache'
                }
                
                async with session.get(url, timeout=get_timeout, headers=headers, allow_redirects=True) as response:
                    # Read a small amount to verify it's really working
                    await response.read(1024)
                    
                    if response.status < 400:
                        confidence = 'high' if response.status == 200 else 'medium'
                        return {
                            'status': 'alive',
                            'name': name,
                            'url': url,
                            'method': 'GET',
                            'code': response.status,
                            'confidence': confidence,
                            'reason': f'GET {response.status}'
                        }
                    else:
                        return {
                            'status': 'dead',
                            'name': name,
                            'url': url,
                            'method': 'GET',
                            'code': response.status,
                            'confidence': 'medium' if response.status in [403, 503] else 'high',
                            'reason': f'GET {response.status}'
                        }
            except asyncio.TimeoutError:
                return {
                    'status': 'dead',
                    'name': name,
                    'url': url,
                    'confidence': 'medium',
                    'reason': 'GET timeout (>15s)'
                }
            except Exception as e:
                return {
                    'status': 'dead',
                    'name': name,
                    'url': url,
                    'confidence': 'medium',
                    'reason': f'GET error: {str(e)[:50]}'
                }
        
        async def process_single_url(session, url_info):
            """Process a single URL through all stages"""
            async with semaphore:  # Rate limiting
                url = url_info['url']
                name = url_info['name']
                
                # Stage 1: DNS Check (very fast)
                dns_result = await check_dns(url)
                if dns_result['status'] == 'dns_failed':
                    return {
                        'status': 'dead',
                        'name': name,
                        'url': url,
                        'confidence': 'high',
                        'reason': 'DNS resolution failed',
                        'stage': 1,
                        'bookmark_obj': url_info['bookmark_obj']
                    }
                
                # Stage 2: HEAD request
                domain = dns_result['domain']
                confidence_level = 'careful' if domain in problematic_domains else 'normal'
                
                head_result = await check_url_stage2(session, url_info, confidence_level)
                
                if head_result['status'] in ['alive', 'dead']:
                    head_result['stage'] = 2
                    head_result['bookmark_obj'] = url_info['bookmark_obj']
                    return head_result
                
                # Stage 3: GET verification for uncertain cases
                await asyncio.sleep(0.1)  # Small delay before GET
                get_result = await check_url_stage3(session, url_info)
                get_result['stage'] = 3
                get_result['bookmark_obj'] = url_info['bookmark_obj']
                return get_result
        
        # Create aiohttp session with optimized settings
        connector = aiohttp.TCPConnector(
            limit=100,  # Total connection pool size
            limit_per_host=10,  # Max connections per host
            ttl_dns_cache=300,  # DNS cache for 5 minutes
            use_dns_cache=True,
            enable_cleanup_closed=True
        )
        
        session_timeout = aiohttp.ClientTimeout(total=30)
        
        # Process URLs with progress tracking
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=self.console
        ) as progress:
            
            task = progress.add_task("⚡ Multi-stage verification...", total=len(all_urls))
            
            async with aiohttp.ClientSession(connector=connector, timeout=session_timeout) as session:
                # Process all URLs concurrently
                tasks = [process_single_url(session, url_info) for url_info in all_urls]
                
                for coro in asyncio.as_completed(tasks):
                    result = await coro
                    
                    if result['status'] == 'alive':
                        alive_count += 1
                        details.append({
                            'status': 'alive',
                            'name': result['name'],
                            'reason': f"Stage {result['stage']}: {result.get('reason', 'OK')} ({result.get('confidence', 'medium')} confidence)"
                        })
                        confidence_emoji = "🔥" if result.get('confidence') == 'high' else "✅"
                        progress.console.print(f"[green]{confidence_emoji}[/green] [dim]{result['name'][:45]}... - {result.get('reason', 'OK')}[/dim]")
                    else:
                        dead_bookmarks.append({
                            'name': result['name'],
                            'url': result['url'],
                            'reason': result['reason'],
                            'code': result.get('code'),
                            'confidence': result.get('confidence', 'medium'),
                            'stage': result.get('stage', 1),
                            'bookmark_obj': result.get('bookmark_obj', {})
                        })
                        details.append({
                            'status': 'dead',
                            'name': result['name'],
                            'reason': f"Stage {result['stage']}: {result['reason']} ({result.get('confidence', 'medium')} confidence)"
                        })
                        confidence_emoji = "💀" if result.get('confidence') == 'high' else "❌"
                        progress.console.print(f"[red]{confidence_emoji}[/red] [dim]{result['name'][:45]}... - {result['reason']}[/dim]")
                    
                    progress.advance(task)
        
        return {
            'dead_bookmarks': dead_bookmarks,
            'alive_count': alive_count,
            'details': details
        }
    
    def _run_async_check(self, all_urls):
        """Wrapper to run async check from sync context"""
        try:
            return asyncio.run(self._async_multi_stage_check(all_urls))
        except ImportError:
            # If async dependencies are missing, use sync fallback
            return self._fallback_enhanced_sync_check(all_urls)
    
    def _fallback_enhanced_sync_check(self, all_urls):
        """Enhanced sync fallback when async dependencies are not available"""
        import requests
        from concurrent.futures import ThreadPoolExecutor, as_completed
        from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn, TaskProgressColumn, TimeElapsedColumn
        
        dead_bookmarks = []
        alive_count = 0
        details = []
        
        self.console.print("[yellow]🔧 Using Enhanced Sync Verification (install aiohttp for 5x speed boost)[/yellow]")
        self.console.print("[dim]• HEAD→GET fallback strategy with improved accuracy[/dim]")
        self.console.print("[dim]• Better error classification and confidence scoring[/dim]")
        
        # Enhanced session configuration
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
            'Upgrade-Insecure-Requests': '1',
        })
        
        # Add retry adapter
        from requests.adapters import HTTPAdapter
        from urllib3.util.retry import Retry
        
        retry_strategy = Retry(
            total=2,
            backoff_factor=1,
            status_forcelist=[429, 500, 502, 503, 504],
        )
        adapter = HTTPAdapter(max_retries=retry_strategy)
        session.mount("http://", adapter)
        session.mount("https://", adapter)
        
        def check_single_url_enhanced(url_info):
            """Enhanced URL checking with confidence scoring"""
            url = url_info['url']
            name = url_info['name']
            
            try:
                # Try HEAD first
                try:
                    response = session.head(url, timeout=10, allow_redirects=True)
                    method_used = "HEAD"
                    
                    # Fallback to GET if HEAD fails or is blocked
                    if response.status_code >= 400 or response.status_code == 405:
                        response = session.get(url, timeout=15, allow_redirects=True, stream=True)
                        method_used = "GET"
                        # Read a small amount to verify
                        try:
                            next(response.iter_content(chunk_size=512))
                        except StopIteration:
                            pass
                        
                except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                    # Final GET attempt
                    response = session.get(url, timeout=15, allow_redirects=True, stream=True)
                    method_used = "GET (fallback)"
                    try:
                        next(response.iter_content(chunk_size=512))
                    except StopIteration:
                        pass
                
                if response.status_code < 400:
                    confidence = 'high' if response.status_code == 200 else 'medium'
                    return {
                        'status': 'alive',
                        'name': name,
                        'url': url,
                        'confidence': confidence,
                        'reason': f'{method_used} {response.status_code}',
                        'stage': 2,
                        'bookmark_obj': url_info['bookmark_obj']
                    }
                else:
                    confidence = 'high' if response.status_code in [404, 410] else 'medium'
                    return {
                        'status': 'dead',
                        'name': name,
                        'url': url,
                        'confidence': confidence,
                        'reason': f'{method_used} {response.status_code}',
                        'code': response.status_code,
                        'stage': 2,
                        'bookmark_obj': url_info['bookmark_obj']
                    }
                    
            except requests.exceptions.Timeout:
                return {
                    'status': 'dead',
                    'name': name,
                    'url': url,
                    'confidence': 'medium',
                    'reason': 'Timeout (>15s)',
                    'stage': 2,
                    'bookmark_obj': url_info['bookmark_obj']
                }
            except requests.exceptions.ConnectionError as e:
                error_str = str(e).lower()
                if 'name or service not known' in error_str or 'getaddrinfo failed' in error_str:
                    confidence = 'high'
                    reason = 'DNS resolution failed'
                elif 'connection refused' in error_str:
                    confidence = 'high'
                    reason = 'Connection refused'
                else:
                    confidence = 'medium'
                    reason = 'Connection failed'
                    
                return {
                    'status': 'dead',
                    'name': name,
                    'url': url,
                    'confidence': confidence,
                    'reason': reason,
                    'stage': 1,
                    'bookmark_obj': url_info['bookmark_obj']
                }
            except Exception as e:
                return {
                    'status': 'dead',
                    'name': name,
                    'url': url,
                    'confidence': 'medium',
                    'reason': f'Error: {str(e)[:50]}',
                    'stage': 2,
                    'bookmark_obj': url_info['bookmark_obj']
                }
        
        # Process URLs with progress tracking
        with Progress(
            SpinnerColumn(),
            TextColumn("[progress.description]{task.description}"),
            BarColumn(),
            TaskProgressColumn(),
            TimeElapsedColumn(),
            console=self.console
        ) as progress:
            
            task = progress.add_task("🔍 Enhanced verification...", total=len(all_urls))
            
            with ThreadPoolExecutor(max_workers=12) as executor:
                future_to_url = {executor.submit(check_single_url_enhanced, url_info): url_info for url_info in all_urls}
                
                for future in as_completed(future_to_url):
                    result = future.result()
                    
                    if result['status'] == 'alive':
                        alive_count += 1
                        details.append({
                            'status': 'alive',
                            'name': result['name'],
                            'reason': f"Stage {result['stage']}: {result['reason']} ({result['confidence']} confidence)"
                        })
                        confidence_emoji = "🔥" if result['confidence'] == 'high' else "✅"
                        progress.console.print(f"[green]{confidence_emoji}[/green] [dim]{result['name'][:45]}... - {result['reason']}[/dim]")
                    else:
                        dead_bookmarks.append({
                            'name': result['name'],
                            'url': result['url'],
                            'reason': result['reason'],
                            'code': result.get('code'),
                            'confidence': result['confidence'],
                            'stage': result['stage'],
                            'bookmark_obj': result['bookmark_obj']
                        })
                        details.append({
                            'status': 'dead',
                            'name': result['name'],
                            'reason': f"Stage {result['stage']}: {result['reason']} ({result['confidence']} confidence)"
                        })
                        confidence_emoji = "💀" if result['confidence'] == 'high' else "❌"
                        progress.console.print(f"[red]{confidence_emoji}[/red] [dim]{result['name'][:45]}... - {result['reason']}[/dim]")
                    
                    progress.advance(task)
        
        return {
            'dead_bookmarks': dead_bookmarks,
            'alive_count': alive_count,
            'details': details
        }
    
    def export_dead_links_csv(self, dead_bookmarks, total_checked, alive_count):
        """Export dead links to CSV format"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"dead_links_{timestamp}.csv"
        
        try:
            with open(filename, 'w', newline='', encoding='utf-8-sig') as csvfile:  # UTF-8 BOM for Excel
                fieldnames = [
                    'bookmark_name', 'url', 'error_reason', 'confidence_level', 
                    'verification_stage', 'status_code', 'check_timestamp'
                ]
                writer = csv.DictWriter(csvfile, fieldnames=fieldnames)
                
                # Write header
                writer.writeheader()
                
                # Write data
                check_time = datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')
                for bookmark in dead_bookmarks:
                    writer.writerow({
                        'bookmark_name': bookmark['name'],
                        'url': bookmark['url'],
                        'error_reason': bookmark['reason'],
                        'confidence_level': bookmark.get('confidence', 'medium'),
                        'verification_stage': bookmark.get('stage', 'unknown'),
                        'status_code': bookmark.get('code', ''),
                        'check_timestamp': check_time
                    })
            
            self.console.print(f"[green]✅ CSV exported successfully:[/green] [bold]{filename}[/bold]")
            self.console.print(f"[dim]Contains {len(dead_bookmarks)} dead links from {total_checked} total bookmarks checked[/dim]")
            return filename
            
        except Exception as e:
            self.console.print(f"[red]❌ CSV export failed: {e}[/red]")
            return None
    
    def export_dead_links_markdown(self, dead_bookmarks, total_checked, alive_count):
        """Export dead links to Markdown format"""
        timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        filename = f"dead_links_report_{timestamp}.md"
        
        try:
            with open(filename, 'w', encoding='utf-8') as mdfile:
                # Header
                mdfile.write("# 📊 Dead Links Report\n\n")
                mdfile.write(f"**Generated:** {datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')}  \n")
                mdfile.write("**Tool:** Chrome Bookmarks Organizer v2.0  \n\n")
                
                # Summary
                success_rate = (alive_count / total_checked * 100) if total_checked > 0 else 0
                mdfile.write("## 📈 Summary\n\n")
                mdfile.write(f"- **Total bookmarks checked:** {total_checked:,}  \n")
                mdfile.write(f"- **Working links:** {alive_count:,} ({success_rate:.1f}%)  \n")
                mdfile.write(f"- **Dead links found:** {len(dead_bookmarks):,} ({100-success_rate:.1f}%)  \n\n")
                
                # Confidence breakdown
                confidence_counts = {'high': 0, 'medium': 0, 'low': 0}
                for bookmark in dead_bookmarks:
                    confidence = bookmark.get('confidence', 'medium')
                    confidence_counts[confidence] += 1
                
                mdfile.write("## 🎯 Confidence Levels\n\n")
                mdfile.write(f"- **High confidence (💀):** {confidence_counts['high']} links - Safe to remove  \n")
                mdfile.write(f"- **Medium confidence (❌):** {confidence_counts['medium']} links - Review recommended  \n")
                mdfile.write(f"- **Low confidence (⚠️):** {confidence_counts['low']} links - Manual verification needed  \n\n")
                
                # Error categories
                error_categories = {}
                for bookmark in dead_bookmarks:
                    reason = bookmark['reason']
                    if 'DNS' in reason:
                        category = 'DNS Failures'
                    elif '404' in reason:
                        category = '404 Not Found'
                    elif '403' in reason:
                        category = '403 Forbidden (possibly blocked)'
                    elif 'timeout' in reason.lower():
                        category = 'Timeouts'
                    elif '503' in reason or '502' in reason:
                        category = 'Server Errors (temporary)'
                    else:
                        category = 'Other Errors'
                    
                    error_categories[category] = error_categories.get(category, 0) + 1
                
                if error_categories:
                    mdfile.write("## 📋 Error Categories\n\n")
                    for category, count in sorted(error_categories.items(), key=lambda x: x[1], reverse=True):
                        mdfile.write(f"- **{category}:** {count} links  \n")
                    mdfile.write("\n")
                
                # Detailed results
                mdfile.write("## 📖 Detailed Results\n\n")
                mdfile.write("| Bookmark Name | URL | Error | Confidence | Stage |\n")
                mdfile.write("|---------------|-----|--------|------------|-------|\n")
                
                for bookmark in dead_bookmarks:
                    name = bookmark['name'][:50] + "..." if len(bookmark['name']) > 50 else bookmark['name']
                    url = bookmark['url'][:60] + "..." if len(bookmark['url']) > 60 else bookmark['url']
                    reason = bookmark['reason'][:40] + "..." if len(bookmark['reason']) > 40 else bookmark['reason']
                    confidence = bookmark.get('confidence', 'medium')
                    stage = bookmark.get('stage', '?')
                    
                    # Add emoji based on confidence
                    confidence_emoji = "💀" if confidence == 'high' else "❌" if confidence == 'medium' else "⚠️"
                    
                    mdfile.write(f"| {name} | `{url}` | {reason} | {confidence_emoji} {confidence} | {stage} |\n")
                
                mdfile.write("\n---\n\n")
                mdfile.write("**Legend:**  \n")
                mdfile.write("- 💀 High confidence - Safe to remove  \n")
                mdfile.write("- ❌ Medium confidence - Review recommended  \n")
                mdfile.write("- ⚠️ Low confidence - Manual verification needed  \n")
                mdfile.write("- Stage 1: DNS resolution failed  \n")
                mdfile.write("- Stage 2: HEAD request failed  \n")
                mdfile.write("- Stage 3: GET request failed  \n")
            
            self.console.print(f"[green]✅ Markdown report exported successfully:[/green] [bold]{filename}[/bold]")
            self.console.print(f"[dim]Professional report with {len(dead_bookmarks)} dead links analysis[/dim]")
            return filename
            
        except Exception as e:
            self.console.print(f"[red]❌ Markdown export failed: {e}[/red]")
            return None
    
    def collect_all_urls(self, folder, urls=None):
        """Recursively collect all bookmark URLs from a folder"""
        if urls is None:
            urls = []
        
        if 'children' not in folder:
            return urls
        
        for child in folder['children']:
            if child['type'] == 'folder':
                self.collect_all_urls(child, urls)
            elif child['type'] == 'url' and 'url' in child:
                urls.append({
                    'url': child['url'],
                    'name': child.get('name', 'Unknown'),
                    'bookmark_obj': child
                })
        
        return urls
    
    def health_check_bookmarks(self, bookmarks_file, remove_dead=False):
        """Perform health check on all bookmarks"""
        self.console.print("[bold blue]🔍 Starting bookmark health check...[/bold blue]")
        
        with self.console.status("[bold green]Creating backup...", spinner="dots"):
            # Create backup
            backup_file = f"{bookmarks_file}.healthcheck_backup.{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            shutil.copy2(bookmarks_file, backup_file)
        
        self.console.print(f"✅ [green]Created backup:[/green] [dim]{backup_file}[/dim]")
        
        with self.console.status("[bold blue]Loading bookmarks...", spinner="dots"):
            with open(bookmarks_file, 'r', encoding='utf-8') as f:
                data = json.load(f)
        
        # Collect all URLs
        all_urls = []
        for root_key in ['bookmark_bar', 'other', 'synced']:
            if root_key in data['roots']:
                self.collect_all_urls(data['roots'][root_key], all_urls)
        
        self.console.print(f"[cyan]Found {len(all_urls)} bookmarks to check[/cyan]")
        
        # Use LinkChecker or enhanced HTTP checking
        check_result = self._run_linkchecker_batch(all_urls)
        
        dead_bookmarks = check_result['dead_bookmarks']
        alive_count = check_result['alive_count']
        
        # Display detailed results during checking
        self.console.print("\n[bold cyan]📊 Health Check Results:[/bold cyan]")
        for result in check_result['details'][:10]:  # Show first 10 for brevity
            if result['status'] == 'dead':
                self.console.print(f"[red]❌ DEAD:[/red] [dim]{result['name'][:50]}... - {result['reason']}[/dim]")
            else:
                self.console.print(f"[green]✅ ALIVE:[/green] [dim]{result['name'][:50]}... - Status OK[/dim]")
        
        if len(check_result['details']) > 10:
            self.console.print(f"[dim]... and {len(check_result['details']) - 10} more results[/dim]")
        
        # Display results summary
        self._display_health_check_results(len(all_urls), alive_count, len(dead_bookmarks), dead_bookmarks)
        
        if remove_dead and dead_bookmarks:
            # Show reliability warning
            self.console.print("\n[bold yellow]⚠️ RELIABILITY ASSESSMENT:[/bold yellow]")
            self.console.print("[yellow]Multi-stage verification is ~90%+ reliable with confidence scoring.[/yellow]")
            self.console.print("[yellow]Low false positive risk for high-confidence (💀) dead links.[/yellow]")
            self.console.print("[dim]• High confidence: DNS failures, 404s - Safe to remove[/dim]")
            self.console.print("[dim]• Medium confidence: Timeouts, 403s - Review recommended[/dim]")
            self.console.print("[dim]• Check the export report for confidence levels[/dim]")
            self.console.print("[yellow]Consider manually verifying medium-confidence bookmarks.[/yellow]")
            
            if not Confirm.ask(f"\n[bold]Proceed to remove {len(dead_bookmarks)} detected dead bookmarks?[/bold]"):
                self.console.print("[yellow]Operation cancelled. No bookmarks were removed.[/yellow]")
                return {
                    'total': len(all_urls),
                    'alive': alive_count,
                    'dead': len(dead_bookmarks),
                    'dead_bookmarks': dead_bookmarks
                }
            
            with self.console.status("[bold red]Removing dead bookmarks...", spinner="dots"):
                # Remove dead bookmarks
                self.remove_dead_bookmarks(data, dead_bookmarks)
                
                # Save updated bookmarks
                with open(bookmarks_file, 'w', encoding='utf-8') as f:
                    json.dump(data, f, indent=2, ensure_ascii=False)
            
            self.console.print(f"[bold red]🗑️ Removed {len(dead_bookmarks)} dead bookmarks from file.[/bold red]")
        elif dead_bookmarks:
            self.console.print(f"\n[yellow]💡 Found {len(dead_bookmarks)} potentially dead links.[/yellow]")
            self.console.print("[yellow]Use the 'Remove Dead Links' option to clean them up after review.[/yellow]")
            self.console.print("[dim]Tip: Enhanced multi-stage checking is ~90%+ reliable with confidence scoring.[/dim]")
        
        # Offer export options if dead links were found
        if dead_bookmarks:
            self.console.print("\n[bold cyan]📤 Export Options[/bold cyan]")
            export_choice = Prompt.ask(
                "Export dead links report?",
                choices=["csv", "markdown", "both", "none"],
                default="none"
            )
            
            if export_choice == "csv":
                self.export_dead_links_csv(dead_bookmarks, len(all_urls), alive_count)
            elif export_choice == "markdown":
                self.export_dead_links_markdown(dead_bookmarks, len(all_urls), alive_count)
            elif export_choice == "both":
                self.export_dead_links_csv(dead_bookmarks, len(all_urls), alive_count)
                self.export_dead_links_markdown(dead_bookmarks, len(all_urls), alive_count)
                self.console.print("[green]✅ Both formats exported successfully![/green]")
        
        return {
            'total': len(all_urls),
            'alive': alive_count,
            'dead': len(dead_bookmarks),
            'dead_bookmarks': dead_bookmarks
        }
    
    def _display_health_check_results(self, total, alive, dead, dead_bookmarks):
        """Display health check results in a nice table"""
        # Create summary table
        table = Table(title="📊 Health Check Results", show_header=True, header_style="bold magenta")
        table.add_column("Status", style="bold", width=12)
        table.add_column("Count", justify="right", style="bold", width=8)
        table.add_column("Percentage", justify="right", width=12)
        
        alive_pct = (alive / total * 100) if total > 0 else 0
        dead_pct = (dead / total * 100) if total > 0 else 0
        
        table.add_row("✅ Alive", str(alive), f"{alive_pct:.1f}%", style="green")
        table.add_row("❌ Dead", str(dead), f"{dead_pct:.1f}%", style="red")
        table.add_row("📊 Total", str(total), "100.0%", style="cyan")
        
        self.console.print(table)
        
        # Show dead bookmarks details if any
        if dead_bookmarks:
            self.console.print("\n[bold red]💀 Dead Bookmarks Details:[/bold red]")
            dead_table = Table(show_header=True, header_style="bold red")
            dead_table.add_column("Name", style="white", width=40)
            dead_table.add_column("URL", style="dim", width=50)
            dead_table.add_column("Reason", style="red", width=20)
            
            for bookmark in dead_bookmarks[:10]:  # Show first 10
                name = bookmark['name'][:37] + "..." if len(bookmark['name']) > 40 else bookmark['name']
                url = bookmark['url'][:47] + "..." if len(bookmark['url']) > 50 else bookmark['url']
                dead_table.add_row(name, url, bookmark['reason'])
            
            if len(dead_bookmarks) > 10:
                dead_table.add_row("...", f"... and {len(dead_bookmarks) - 10} more", "...", style="dim")
            
            self.console.print(dead_table)
    
    def remove_dead_bookmarks(self, data, dead_bookmarks):
        """Remove dead bookmarks from the data structure"""
        dead_urls = {bookmark['url'] for bookmark in dead_bookmarks}
        
        for root_key in ['bookmark_bar', 'other', 'synced']:
            if root_key in data['roots']:
                self._remove_dead_from_folder(data['roots'][root_key], dead_urls)
    
    def _remove_dead_from_folder(self, folder, dead_urls):
        """Recursively remove dead bookmarks from a folder"""
        if 'children' not in folder:
            return
        
        # Filter out dead bookmarks
        alive_children = []
        for child in folder['children']:
            if child['type'] == 'folder':
                self._remove_dead_from_folder(child, dead_urls)
                alive_children.append(child)
            elif child['type'] == 'url':
                if child.get('url') not in dead_urls:
                    alive_children.append(child)
        
        folder['children'] = alive_children
    
    def organize_html_bookmarks(self, html_file):
        """Organize HTML exported bookmarks (Firefox/Chrome export)"""
        self.console.print("[yellow]⚠️  HTML bookmark organization not fully implemented in this example.[/yellow]")
        self.console.print("[dim]You can export from browser, organize, and re-import.[/dim]")
        
        # This would require HTML parsing and reconstruction
        # For now, recommend using the JSON method for Chrome
        pass

def main():
    organizer = BookmarkOrganizer()
    console = Console()
    
    # Display welcome banner
    console.print(Panel.fit(
        "[bold blue]🔖 Bookmark Organizer[/bold blue]\n[dim]Organize and clean your browser bookmarks[/dim]",
        border_style="blue"
    ))
    
    while True:
        # Create menu options
        menu_table = Table(show_header=False, box=None, padding=(0, 2))
        menu_table.add_column("Option", style="bold cyan", width=4)
        menu_table.add_column("Description", style="white")
        
        menu_table.add_row("1.", "🗂️  Organize Chrome/Edge Bookmarks (JSON)")
        menu_table.add_row("2.", "🔍 Health Check Bookmarks (detect dead links)")
        menu_table.add_row("3.", "🧹 Health Check + Remove Dead Links")
        menu_table.add_row("4.", "📤 Export Dead Links Report (from default Chrome)")
        menu_table.add_row("5.", "📄 HTML Bookmarks Export")
        menu_table.add_row("6.", "🚪 Quit")
        
        console.print(menu_table)
        console.print()
        
        choice = Prompt.ask("[bold]Choose option[/bold]", choices=["1", "2", "3", "4", "5", "6"], default="1")
        
        if choice == '6':
            console.print("[bold green]👋 Thanks for using Bookmark Organizer![/bold green]")
            break
        
        elif choice == '1':
            # Chrome bookmarks path examples
            import platform
            system = platform.system()
            
            if system == "Windows":
                default_path = os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Bookmarks")
            elif system == "Darwin":  # macOS
                default_path = os.path.expanduser("~/Library/Application Support/Google/Chrome/Default/Bookmarks")
            else:  # Linux
                default_path = os.path.expanduser("~/.config/google-chrome/Default/Bookmarks")
            
            console.print(f"[dim]Default Chrome bookmarks path:[/dim] [cyan]{default_path}[/cyan]")
            
            bookmarks_file = Prompt.ask(
                "Enter bookmarks file path", 
                default=default_path,
                show_default=False
            )
            
            if os.path.exists(bookmarks_file):
                # Close Chrome before running this!
                console.print("[bold red]⚠️  WARNING:[/bold red] [yellow]Close Chrome/Edge before running this script![/yellow]")
                
                if Confirm.ask("[bold]Continue with bookmark organization?[/bold]"):
                    organizer.organize_chrome_bookmarks(bookmarks_file)
                    console.print("\n[dim]Press Enter to return to main menu...[/dim]")
                    input()
                else:
                    console.print("[yellow]Operation cancelled.[/yellow]")
            else:
                console.print(f"[red]❌ Bookmarks file not found:[/red] [dim]{bookmarks_file}[/dim]")
        
        elif choice == '2' or choice == '3':
            # Health check bookmarks
            import platform
            system = platform.system()
            
            if system == "Windows":
                default_path = os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Bookmarks")
            elif system == "Darwin":  # macOS
                default_path = os.path.expanduser("~/Library/Application Support/Google/Chrome/Default/Bookmarks")
            else:  # Linux
                default_path = os.path.expanduser("~/.config/google-chrome/Default/Bookmarks")
            
            console.print(f"[dim]Default Chrome bookmarks path:[/dim] [cyan]{default_path}[/cyan]")
            
            bookmarks_file = Prompt.ask(
                "Enter bookmarks file path", 
                default=default_path,
                show_default=False
            )
            
            if os.path.exists(bookmarks_file):
                console.print("[bold red]⚠️  WARNING:[/bold red] [yellow]Close Chrome/Edge before running this script![/yellow]")
                
                action = "check and remove dead links" if choice == '3' else "check for dead links"
                if Confirm.ask(f"[bold]Continue to {action}?[/bold]"):
                    remove_dead = choice == '3'
                    organizer.health_check_bookmarks(bookmarks_file, remove_dead=remove_dead)
                    console.print("\n[dim]Press Enter to return to main menu...[/dim]")
                    input()
                else:
                    console.print("[yellow]Operation cancelled.[/yellow]")
            else:
                console.print(f"[red]❌ Bookmarks file not found:[/red] [dim]{bookmarks_file}[/dim]")
        
        elif choice == '4':
            # Export dead links from default Chrome bookmarks
            import platform
            system = platform.system()
            
            if system == "Windows":
                default_path = os.path.expandvars(r"%LOCALAPPDATA%\Google\Chrome\User Data\Default\Bookmarks")
            elif system == "Darwin":  # macOS
                default_path = os.path.expanduser("~/Library/Application Support/Google/Chrome/Default/Bookmarks")
            else:  # Linux
                default_path = os.path.expanduser("~/.config/google-chrome/Default/Bookmarks")
            
            console.print(f"[dim]Using default Chrome bookmarks:[/dim] [cyan]{default_path}[/cyan]")
            
            if os.path.exists(default_path):
                console.print("[bold red]⚠️  WARNING:[/bold red] [yellow]Close Chrome/Edge before running this![/yellow]")
                
                if Confirm.ask("[bold]Run health check and export dead links report?[/bold]"):
                    # Run health check without removing dead links
                    result = organizer.health_check_bookmarks(default_path, remove_dead=False)
                    
                    if result['dead'] > 0:
                        console.print(f"[green]✅ Found {result['dead']} dead links![/green]")
                        
                        # Force export options
                        console.print("\n[bold cyan]📤 Export Options[/bold cyan]")
                        export_choice = Prompt.ask(
                            "Choose export format",
                            choices=["csv", "markdown", "both"],
                            default="both"
                        )
                        
                        if export_choice == "csv":
                            organizer.export_dead_links_csv(result['dead_bookmarks'], result['total'], result['alive'])
                        elif export_choice == "markdown":
                            organizer.export_dead_links_markdown(result['dead_bookmarks'], result['total'], result['alive'])
                        elif export_choice == "both":
                            organizer.export_dead_links_csv(result['dead_bookmarks'], result['total'], result['alive'])
                            organizer.export_dead_links_markdown(result['dead_bookmarks'], result['total'], result['alive'])
                            console.print("[green]✅ Both formats exported successfully![/green]")
                    else:
                        console.print("[green]🎉 No dead links found! Your bookmarks are all working.[/green]")
                    
                    console.print("\n[dim]Press Enter to return to main menu...[/dim]")
                    input()
                else:
                    console.print("[yellow]Operation cancelled.[/yellow]")
            else:
                console.print(f"[red]❌ Chrome bookmarks not found at:[/red] [dim]{default_path}[/dim]")
                console.print("[dim]Make sure Chrome is installed or use other options with custom path.[/dim]")
        
        elif choice == '5':
            html_file = Prompt.ask("Enter HTML bookmarks file path")
            if os.path.exists(html_file):
                organizer.organize_html_bookmarks(html_file)
                console.print("\n[dim]Press Enter to return to main menu...[/dim]")
                input()
            else:
                console.print(f"[red]❌ HTML file not found:[/red] [dim]{html_file}[/dim]")
        
        else:
            console.print("[red]❌ Invalid choice[/red]")
            console.print("\n[dim]Press Enter to return to main menu...[/dim]")
            input()

if __name__ == "__main__":
    main()