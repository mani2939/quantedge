export default {
  devIndicators: false,
  async rewrites() {
    return [{source:'/api/:path*',destination:'http://127.0.0.1:8766/api/:path*'}]
  }
}
