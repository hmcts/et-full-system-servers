# frozen_string_literal: true

require "json"
require "net/http"
require "open3"
require "securerandom"

module ProxyRoutes
  def self.caddy_request(method, path, body = nil)
    client = Net::HTTP.new("127.0.0.1", 2019, nil)
    response = client.send_request(method, path, body && JSON.generate(body), "Content-Type" => "application/json")
    unless response.is_a?(Net::HTTPSuccess)
      raise "Caddy #{method} #{path} failed (HTTP #{response.code}): #{response.body}"
    end
    JSON.parse(response.body) unless response.body.to_s.empty?
  end

  def self.caddy_route(hostname, port, vite_port: nil)
    servers = caddy_request("GET", "/config/apps/http/servers")
    server = servers.find do |_name, config|
      config.fetch("routes", []).any? do |route|
        route.fetch("match", []).any? { |match| Array(match["host"]).include?(hostname) }
      end
    end
    raise "No Caddy route for #{hostname}" unless server

    id = "et-debug-#{SecureRandom.hex(8)}"
    routes = []
    if vite_port
      handler = upstream(vite_port).merge(headers: { request: { set: { Host: ["127.0.0.1:#{vite_port}"] } } })
      routes << { match: [{ path: ["/vite-dev/*"] }], handle: [handler], terminal: true }
    end
    routes << { handle: [upstream(port)] }
    caddy_request("PUT", "/config/apps/http/servers/#{server.first}/routes/0", {
      "@id" => id, match: [{ host: [hostname] }],
      handle: [{ handler: "subroute", routes: routes }], terminal: true
    })
    -> { caddy_request("DELETE", "/id/#{id}") }
  end

  def self.upstream(port)
    { handler: "reverse_proxy", upstreams: [{ dial: "127.0.0.1:#{port}" }] }
  end

  def self.portless_route(hostname)
    output, status = Open3.capture2("portless", "list", "--json")
    raise "Could not read Portless routes" unless status.success?

    JSON.parse(output).fetch("routes").find { |route| route.fetch("hostname") == hostname }
  end

  def self.portless_alias(service, port)
    hostname = "#{service}.localhost"
    previous = portless_route(hostname)
    if previous && previous.fetch("pid") != 0
      raise "#{hostname} is a process-owned Portless route. Start the normal app separately and use a static alias."
    end

    system("portless", "alias", service, port.to_s, exception: true)
    active = portless_route(hostname)
    unless active&.fetch("port") == port.to_i
      raise "Portless did not register #{hostname} on port #{port}"
    end

    cleanup = lambda do
      if portless_route(hostname) == active
        if previous
          options = []
          if (upstream = previous["upstream"])
            scheme = upstream["tls"] ? "https" : "http"
            options = ["--upstream", upstream["host"] ? "#{scheme}://#{upstream['host']}" : scheme]
          end
          system("portless", "alias", service, previous.fetch("port").to_s, *options, exception: true)
        else
          system("portless", "alias", "--remove", service, exception: true)
        end
      end
    end
    [active.fetch("url"), cleanup]
  end
end
