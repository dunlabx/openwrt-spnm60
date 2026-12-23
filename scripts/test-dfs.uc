// SPDX-License-Identifier: GPL-2.0-only
// Run against the hostapd.uc functions extracted by test-dfs.sh.
function is_equal(a, b) { return sprintf("%J", a) == sprintf("%J", b); }

let hostapd = {
	freq_info: (frequency, sec, width) => ({ frequency, width }),
};

// Include hostapd.uc functions here
function radio(channel, width, family) {
	return {
		channel: "" + channel, frequency: 5000 + channel * 5,
		data: [ "country_code=US", "ieee80211h=1",
			"ht_capab=[HT40+]", family + "_oper_chwidth=" + width ],
	};
}

for (let family in [ "he", "eht" ]) {
	let wide = radio(36, 2, family);
	let narrow = radio(36, 1, family);
	let other = radio(100, 2, family);
	assert(radio_reload_class(wide, wide) == "same");
	assert(radio_reload_class(narrow, wide) == "restart");
	assert(radio_reload_class(wide, narrow) == "restart");
	assert(radio_reload_class(wide, other) == "restart");
	assert(index(iface_gen_config({radio: wide, bss: []}), "\ndfs_restore=1\n") >= 0);
	assert(index(iface_gen_config({radio: narrow, bss: []}), "dfs_restore") < 0);
	wide.channel_follow = true;
	assert(!radio_dfs_restore(wide));
	wide = radio(0, 2, family);
	assert(!radio_dfs_restore(wide));
	wide = radio(36, 2, family);
	wide.data[0] = "country_code=DE";
	assert(!radio_dfs_restore(wide));
	wide = radio(36, 2, family);
	wide.frequency = 2412;
	assert(!radio_dfs_restore(wide));
	wide.frequency = 6115;
	assert(!radio_dfs_restore(wide));
}

let forty = radio(149, 0, "he");
let eighty = radio(149, 1, "he");
assert(radio_reload_class(forty, eighty) == "channel");
assert(radio_reload_class(eighty, forty) == "channel");
for (let w in [ 0, 1, 2 ]) {
	let r = radio(36, w, "he");
	let info = iface_freq_info(null, {radio: r}, {frequency: r.frequency});
	assert(exists(info, "oper_chwidth") && info.oper_chwidth == w);
	for (let f in [ 2412, 6115 ])
		assert(!exists(iface_freq_info(null, {radio: r}, {frequency: f}), "oper_chwidth"));
	r.channel_follow = true;
	assert(!exists(iface_freq_info(null, {radio: r}, {frequency: 5180}), "oper_chwidth"));
}
print("PASS: fixed DFS profile generation, removal and 5 GHz width handoff\n");
