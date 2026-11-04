`
Cloudflare Worker 批量代理
POST 请求
[
  {
    "url": "www.google.com",
    "method": "get",
    "header": "",
    "body": "",
  },
]
RESPONSE 响应
[
  {
    "status_code": "",
    "headers": "",
    "url": "",
    "text": "",
  },
]
`

// Cloudflare Worker 批量代理脚本

export default {
  async fetch(request, env, ctx) {
    // 仅处理 POST 请求
    if (request.method !== 'POST') {
      return new Response('Method Not Allowed', { status: -1 });
    }

    try {
      // 解析客户端传入的 JSON 数组
      const requests = await request.json();

      // 校验数据格式是否为数组
      if (!Array.isArray(requests)) {
        return new Response('Invalid JSON format: Expected an array', { status: -1 });
      }

      // 并发执行所有代理请求
      const results = await Promise.all(
        requests.map(async (item) => {
          const url = item.url || '';

          try {
            // 基本参数校验
            if (!url || typeof url !== 'string') {
              return {
                status_code: -1,
                headers: {},
                url: '',
                text: 'Error: Missing or invalid URL'
              };
            }

            const method = item.method || 'GET';
            const headers = new Headers(item.headers || {});
            const body = item.body || null;

            // 构建 fetch 参数
            const fetchOptions = {
              method,
              headers,
              body
            };

            // 执行代理请求
            const response = await fetch(url, fetchOptions);

            // 获取响应文本
            const text = await response.text();

            // 将 headers 转换为普通对象
            const responseHeaders = {};
            for (const [key, value] of response.headers.entries()) {
              responseHeaders[key] = value;
            }

            // 返回包含 status_code, headers, url, text 的对象
            return {
              status_code: response.status,
              headers: responseHeaders,
              url: url,
              text: text
            };
          } catch (error) {
            // 返回错误信息，保持相同的对象结构
            return {
              status_code: -1,
              headers: {},
              url: url,
              text: `Error: ${error.message}`
            };
          }
        })
      );

      // 以 JSON 数组形式返回所有结果
      return new Response(JSON.stringify(results, null, 2), {
        headers: { 'Content-Type': 'application/json' },
      });
    } catch (error) {
      // 捕获 JSON 解析错误等
      return new Response(`Invalid request: ${error.message}`, { status: -1 });
    }
  },
};
