# Integration Requirements

## Phase 2 Integration Preparation

Phase 1 RSS monitoring must be compatible with Phase 2 (Telegram monitoring) for multi-source data aggregation.

## Data Format Standards

### Project Data Schema
```json
{
  "project_id": "unique_identifier",
  "name": "Project Name",
  "source": "rss",
  "source_details": {
    "feed_title": "Ethereum Blog",
    "article_url": "https://...",
    "article_title": "...",
    "published_date": "2024-01-15T10:30:00Z"
  },
  "detection": {
    "confidence_score": 0.85,
    "keywords_found": ["mainnet", "launch", "token"],
    "indicators": {
      "github_repo": "https://github.com/...",
      "contract_address": "0x...",
      "website": "https://..."
    }
  },
  "classification": {
    "project_type": "defi|nft|dao|infrastructure|gaming",
    "stage": "concept|development|testnet|mainnet|launched",
    "category": "L1|L2|dapp|tool|protocol"
  },
  "metadata": {
    "first_detected": "2024-01-15T10:30:00Z",
    "last_updated": "2024-01-15T10:30:00Z",
    "detection_count": 1
  }
}
```

### Daily Output Format
```json
{
  "report_date": "2024-01-15",
  "source": "rss_monitor_phase1",
  "summary": {
    "total_articles": 156,
    "potential_projects": 3,
    "high_confidence": 1,
    "medium_confidence": 2,
    "low_confidence": 0
  },
  "projects": [
    // Array of project objects using schema above
  ],
  "statistics": {
    "feeds_processed": 598,
    "feeds_failed": 2,
    "processing_time_seconds": 245
  }
}
```

## Unique Project Identification

### ID Generation Strategy
```python
project_id = hash(
    project_name.lower().strip() + 
    primary_domain + 
    first_detection_date
)
```

### Deduplication Logic
1. **Name matching** - Fuzzy string matching (>85% similarity)
2. **URL matching** - Same GitHub repo or official website
3. **Contract matching** - Identical contract addresses
4. **Cross-reference** - Check against Phase 2 discoveries

## Data Exchange Interface

### File-based Integration (Phase 1)
```
output/
├── daily_findings.json     # Daily discoveries for Phase 2 consumption
├── project_registry.json   # Master project list with IDs
└── integration_log.json    # Cross-phase deduplication log
```

### API Interface (Future)
When web dashboard is implemented:
```
GET /api/projects?date=2024-01-15
GET /api/project/{id}
POST /api/deduplicate (for Phase 2 to submit potential matches)
```

## Cross-Phase Deduplication

### Shared Project Registry
```json
{
  "project_id": "proj_12345",
  "canonical_name": "Example Protocol",
  "aliases": ["ExampleProtocol", "Example DeFi", "EXMP"],
  "sources": {
    "phase1_rss": {
      "first_seen": "2024-01-15",
      "confidence": 0.85,
      "article_count": 3
    },
    "phase2_telegram": {
      "first_seen": "2024-01-16", 
      "confidence": 0.75,
      "mention_count": 12
    }
  }
}
```

### Conflict Resolution
1. **Timestamp Priority** - Earlier detection takes canonical name
2. **Confidence Weighting** - Higher confidence source for classification  
3. **Manual Review** - Flag conflicts >30% confidence difference

## Data Preservation

### Raw Data Storage
- Keep all original RSS articles in SQLite
- Preserve detection logic version numbers
- Maintain audit trail of all deduplication decisions

### Backup Strategy
```bash
# Daily backup to shared location
cp data/rss_feeds.db ../shared/backups/phase1_$(date +%Y%m%d).db
rsync output/ ../shared/phase1_output/
```

## Future Integration Points

### Phase 3+ Preparation
- **On-chain monitoring** - Contract addresses from RSS articles
- **Social signals** - Twitter/Discord mentions from articles  
- **Technical analysis** - GitHub activity from detected repos

### API Evolution
```
/api/v2/projects          # Multi-source aggregated view
/api/v2/sources          # Source reliability scoring
/api/v2/trends           # Cross-phase trend analysis
```