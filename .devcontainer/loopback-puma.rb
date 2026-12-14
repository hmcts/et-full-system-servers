# frozen_string_literal: true

require "puma"
require "puma/configuration"

# The fake service CLIs accept a port but do not expose Puma's bind host.
Puma::DSL.prepend(Module.new do
  def port(port, host = nil)
    super(port, host || "127.0.0.1")
  end
end)
