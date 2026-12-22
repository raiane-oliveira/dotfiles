return {
  {
    "mfussenegger/nvim-jdtls",
    opts = function(_, opts)
      -- jdtls needs a newer JDK than the system default used to build projects.
      table.insert(opts.cmd, "--java-executable=/usr/lib/jvm/java-25-openjdk-amd64/bin/java")
      opts.settings.java.configuration = {
        runtimes = {
          { name = "JavaSE-21", path = "/usr/lib/jvm/java-21-openjdk-amd64", default = true },
        },
      }
    end,
  },
}
