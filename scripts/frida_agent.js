
// Frida Agent to hook OkHttp and capture response bodies
Java.perform(function () {
    console.log("[*] Frida Agent Loaded");

    try {
        var Response = Java.use("okhttp3.Response");
        var ResponseBody = Java.use("okhttp3.ResponseBody");
        var Buffer = Java.use("okio.Buffer");

        // Hooking the Response.body() method is one way, 
        // but hooking RealCall or Interceptors is more reliable.

        // Let's hook okhttp3.RealCall.getResponseWithInterceptorChain
        var RealCall = Java.use("okhttp3.RealCall");
        if (RealCall) {
            RealCall.getResponseWithInterceptorChain.implementation = function () {
                var response = this.getResponseWithInterceptorChain();
                try {
                    var request = response.request();
                    var url = request.url().toString();

                    // Filter for search or instamart
                    if (url.indexOf("search") !== -1 || url.indexOf("instamart") !== -1 || url.indexOf("product") !== -1) {
                        var body = response.body();
                        if (body) {
                            var source = body.source();
                            source.request(9223372036854775807n); // request all
                            var buffer = source.buffer().clone();
                            var content = buffer.readUtf8();

                            send({
                                type: "network_capture",
                                url: url,
                                body: content
                            });
                        }
                    }
                } catch (e) {
                    // console.log("Error in hook: " + e);
                }
                return response;
            };
            console.log("[+] Hooked okhttp3.RealCall");
        }
    } catch (err) {
        console.log("[-] OkHttp3 not found or error: " + err);
    }
});
