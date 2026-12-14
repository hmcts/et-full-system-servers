# frozen_string_literal: true

require "json"
require "open3"

module ProxyRoutes
  STACK_PORTS = {
    "api" => 8080, "et1" => 8081, "et3" => 8083, "admin" => 8084,
    "mail" => 8025, "blob" => 10000, "acas" => 9000, "ccd" => 9100,
    "et-ccd" => 9100, "notify" => 9200
  }.freeze

  def self.prepare_stack
    container = ENV["ET_DEVCONTAINER"] == "1"
    if container
      status = proxy_status
      unless status.fetch("running")
        system("portless", "proxy", "start", "--port", "443", "--https", "--bind-all",
          "--skip-trust", "--no-http-redirect", exception: true)
        status = proxy_status
      end
      unless status["running"] && status["port"] == 443 && status["tls"] && status["bindAll"] &&
             status.fetch("tlds").include?("localhost")
        raise "The container needs Portless HTTPS on port 443 with --bind-all and the localhost TLD. Stop the current proxy, then rerun bin/dev."
      end
      ca = File.join(status.fetch("stateDir"), "ca.pem")
      trusted_ca = "/usr/local/share/ca-certificates/et-dev-portless.crt"
      unless File.file?(trusted_ca) && File.binread(ca) == File.binread(trusted_ca)
        system("sudo", "-n", "install", "-m", "0644", ca, trusted_ca, exception: true)
        system("sudo", "-n", "update-ca-certificates", exception: true)
      end
    else
      require_local_proxy!
    end
    register_stack_routes
  rescue RuntimeError => error
    abort error.message
  end

  def self.proxy_status
    output, status = Open3.capture2("portless", "proxy", "status", "--json")
    raise "Could not read Portless status. Rebuild the devcontainer to get the expected Portless version." unless status.success?

    JSON.parse(output)
  end

  def self.require_local_proxy!
    headers, status = Open3.capture2("curl", "--silent", "--insecure", "--max-time", "3",
      "--noproxy", "*", "--resolve", "localhost:443:127.0.0.1", "--head", "https://localhost/")
    unless status.success? && /^X-Portless: 1\s*$/i.match?(headers)
      raise "Start Portless on HTTPS port 443 before running ET."
    end
  end

  def self.register_stack_routes
    routes = portless_routes
    STACK_PORTS.each do |service, port|
      current = routes.find { |route| route["hostname"] == "#{service}.localhost" }
      next unless current

      unless current["pid"] == 0 && current["port"] == port && !current["upstream"]
        raise "#{service}.localhost already has a different Portless route. Free that name before starting ET."
      end
    end

    STACK_PORTS.each do |service, port|
      next if routes.any? { |route| route["hostname"] == "#{service}.localhost" }

      system("portless", "alias", service, port.to_s, "--tld", "localhost", exception: true)
    end
  end

  def self.portless_routes
    output, status = Open3.capture2("portless", "list", "--json")
    raise "Could not read Portless routes" unless status.success?

    JSON.parse(output).fetch("routes")
  end

  def self.portless_route(hostname)
    portless_routes.find { |route| route.fetch("hostname") == hostname }
  end

  def self.portless_alias(service, port)
    hostname = "#{service}.localhost"
    previous = portless_route(hostname)
    if previous && previous.fetch("pid") != 0
      raise "#{hostname} is a process-owned Portless route. Start the normal app separately and use a static alias."
    end

    system("portless", "alias", service, port.to_s, "--tld", "localhost", exception: true)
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
          system("portless", "alias", service, previous.fetch("port").to_s, "--tld", "localhost", *options, exception: true)
        else
          system("portless", "alias", "--remove", service, "--tld", "localhost", exception: true)
        end
      end
    end
    [active.fetch("url"), cleanup]
  end
end
