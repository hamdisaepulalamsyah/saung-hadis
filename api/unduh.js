// api/unduh.js — Endpoint Proxy Unduh & Pratinjau Naskah Digital Kitab Turats
// Menyajikan file PDF secara same-origin dengan Content-Disposition yang tepat
// sehingga browser langsung mengunduh (attachment) atau mempratinjau (inline) tanpa terlempar ke web luar.

const https = require('https');
const http = require('http');
const { URL } = require('url');

const ALLOWED_HOSTS = [
  'perpustakaanislamdigital.com',
  'archive.org',
  'ia800000.us.archive.org',
  'ia600000.us.archive.org',
  'ia900000.us.archive.org'
];

module.exports = async function handler(req, res) {
  const query = req.query || {};
  let fileTarget = query.file || query.url || '';
  const viewMode = String(query.view || '') === '1';
  let namaFile = query.nama || query.title || 'Kitab_Hadis.pdf';

  if (!fileTarget) {
    res.status(400).json({ error: 'Parameter file atau url tidak disertakan.' });
    return;
  }

  // Jika berupa URL flipbook PKH, ubah ke file PDF langsung
  if (fileTarget.includes('/flip/')) {
    const slug = fileTarget.split('/flip/').pop().split('?')[0].split('#')[0].replace(/\.pdf$/i, '');
    fileTarget = `https://perpustakaanislamdigital.com/pdf/${slug}.pdf`;
  } else if (!fileTarget.startsWith('http://') && !fileTarget.startsWith('https://')) {
    // Jika hanya berupa nama berkas atau slug (mis. "hadis_april2109_802.pdf" atau "hadis_april2109_802")
    const slug = fileTarget.replace(/\.pdf$/i, '');
    fileTarget = `https://perpustakaanislamdigital.com/pdf/${slug}.pdf`;
  }

  let parsedUrl;
  try {
    parsedUrl = new URL(fileTarget);
  } catch (err) {
    res.status(400).json({ error: 'URL berkas tidak valid.' });
    return;
  }

  // Proteksi Host Whitelist
  const isAllowed = ALLOWED_HOSTS.some(h => parsedUrl.hostname === h || parsedUrl.hostname.endsWith('.' + h));
  if (!isAllowed) {
    res.status(403).json({ error: 'Domain sumber berkas tidak diizinkan.' });
    return;
  }

  // Bersihkan nama file dari karakter ilegal
  if (!namaFile.toLowerCase().endsWith('.pdf')) {
    namaFile += '.pdf';
  }
  const cleanFilename = namaFile.replace(/[/\\?%*:|"<>]/g, '_').trim();
  const encodedFilename = encodeURIComponent(cleanFilename);

  // Buat request ke sumber asli
  const client = parsedUrl.protocol === 'http:' ? http : https;
  
  const options = {
    method: 'GET',
    headers: {
      'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
      'Accept': 'application/pdf,*/*',
      'Referer': `${parsedUrl.protocol}//${parsedUrl.hostname}/`
    }
  };

  const proxyReq = client.request(parsedUrl, (upstreamRes) => {
    // Tangani redirect (301, 302, 307, 308)
    if (upstreamRes.statusCode >= 300 && upstreamRes.statusCode < 400 && upstreamRes.headers.location) {
      const redirectUrl = new URL(upstreamRes.headers.location, parsedUrl).href;
      res.writeHead(302, { Location: `/api/unduh?file=${encodeURIComponent(redirectUrl)}&nama=${encodeURIComponent(cleanFilename)}${viewMode ? '&view=1' : ''}` });
      res.end();
      return;
    }

    if (upstreamRes.statusCode !== 200) {
      res.status(upstreamRes.statusCode).json({ error: `Gagal memuat berkas dari server asal (HTTP ${upstreamRes.statusCode})` });
      return;
    }

    // Set header same-origin untuk unduh / pratinjau langsung
    const dispositionType = viewMode ? 'inline' : 'attachment';
    res.setHeader('Content-Type', 'application/pdf');
    res.setHeader('Content-Disposition', `${dispositionType}; filename="${cleanFilename}"; filename*=UTF-8''${encodedFilename}`);
    res.setHeader('Access-Control-Allow-Origin', '*');
    res.setHeader('Cache-Control', 'public, max-age=604800, s-maxage=604800, stale-while-revalidate=86400');
    res.setHeader('Content-Security-Policy', "frame-ancestors 'self' https://saunghadis.com https://www.saunghadis.com;");
    res.setHeader('X-Frame-Options', 'ALLOWALL');
    
    if (upstreamRes.headers['content-length']) {
      res.setHeader('Content-Length', upstreamRes.headers['content-length']);
    }

    upstreamRes.pipe(res);
  });

  proxyReq.on('error', (err) => {
    console.error('[Proxy Unduh Error]:', err.message);
    if (!res.headersSent) {
      res.status(502).json({ error: 'Kendala koneksi ke repositori naskah turats asal.' });
    }
  });

  proxyReq.end();
};
