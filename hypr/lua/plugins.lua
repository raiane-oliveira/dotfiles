-----------------------------
--- PLUGINS ---
-----------------------------

hl.config({
	plugin = {
		overview = {
			onBottom = false,
			autoDrag = true,
			disableBlur = false,
			overrideGaps = false,
		},
		dynamic_cursors = {
			mode = "tilt",
			shake = {
				threshold = 5.0,
				timeout = 3000,
			},
		},
	},
})
