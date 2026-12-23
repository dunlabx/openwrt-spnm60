// SPDX-License-Identifier: BSD-3-Clause
/* Offline regression test for the board's patched hostapd. Include the real
 * state machine and channel helpers. No daemon, shell or radio is launched.
 * Run inside the ARM64 builder with the prepared hostapd tree as cwd. */
#include <assert.h>
#include "src/ap/dfs.c"

static struct hostapd_config conf;
static struct hostapd_bss_config bss_conf, *bss_confs[] = { &bss_conf };
static struct hostapd_data ap, *aps[] = { &ap };
static struct hostapd_iface phy;
static struct hostapd_channel_data channels[20];
static struct hostapd_hw_modes mode;
static struct wpa_channel_info current;
static struct hostapd_channel_data kernel[20];
static struct hostapd_hw_modes snapshot;
static int stops, starts, checks, cac_calls, cac_fail;
static int no_snapshot, domain, csa, missing_info;
static eloop_timeout_handler scheduled;

int os_get_random(unsigned char *buf, size_t len)
{
	memset(buf, 0, len);
	return 0;
}

int eloop_register_timeout(unsigned int sec, unsigned int usec,
			   eloop_timeout_handler handler, void *p, void *data)
{
	assert(!sec && !usec && handler == dfs_restore_channel);
	assert(!scheduled && p == &phy);
	scheduled = handler;
	return 0;
}

int eloop_cancel_timeout(eloop_timeout_handler handler, void *p, void *data)
{
	assert(p == &phy && handler == dfs_restore_channel);
	scheduled = NULL;
	return 0;
}

int hostapd_csa_in_progress(struct hostapd_iface *iface)
{
	return csa;
}

static int channel_info(void *priv, struct wpa_channel_info *ci)
{
	*ci = current;
	return missing_info ? -1 : 0;
}

static const struct wpa_driver_ops driver = { .channel_info = channel_info };

struct hostapd_hw_modes *
hostapd_get_hw_feature_data(struct hostapd_data *hapd, u16 *n, u16 *flags,
			    u8 *region)
{
	checks++;
	*n = 1;
	*flags = 0;
	*region = domain;
	return no_snapshot ? NULL : &snapshot;
}

void hostapd_free_hw_features(struct hostapd_hw_modes *m, size_t n)
{
	assert(m == &snapshot && n == 1);
}

int hostapd_disable_iface(struct hostapd_iface *iface)
{
	assert(!csa && iface == &phy);
	stops++;
	hostapd_dfs_cancel_restore(iface);
	phy.state = HAPD_IFACE_DISABLED;
	return 0;
}

int hostapd_enable_iface(struct hostapd_iface *iface)
{
	assert(iface == &phy);
	starts++;
	phy.state = HAPD_IFACE_HT_SCAN;
	return 0;
}

void hostapd_switch_channel_fallback(struct hostapd_iface *iface,
				    const struct hostapd_freq_params *p)
{
	assert(p->freq == 5000 + 5 * conf.dfs_target);
	assert(p->center_freq1 == 5000 + 5 * conf.dfs_center);
	assert(p->channel == conf.dfs_target && p->bandwidth == 160);
	assert(p->he_enabled && p->eht_enabled == conf.ieee80211be);
	phy.freq = p->freq;
	conf.channel = p->channel;
	conf.secondary_channel = p->sec_channel_offset;
	conf.op_class = 129;
	hostapd_set_oper_chwidth(&conf, CONF_OPER_CHWIDTH_160MHZ);
	hostapd_set_oper_centr_freq_seg0_idx(&conf, conf.dfs_center);
	hostapd_disable_iface(iface);
	memcpy(channels, kernel, sizeof(kernel));
	hostapd_enable_iface(iface);
}

void hostapd_set_state(struct hostapd_iface *iface,
		       enum hostapd_iface_state state)
{
	iface->state = state;
}

int hostapd_start_dfs_cac(struct hostapd_iface *iface,
			  enum hostapd_hw_mode hw, int freq, int channel,
			  int ht, int vht, int he, bool eht, int sec,
			  int width, int seg0, int seg1, bool background)
{
	assert(freq == phy.freq && channel == conf.dfs_target && seg0 == conf.dfs_center && !seg1);
	assert(width == CONF_OPER_CHWIDTH_160MHZ && sec == conf.dfs_secondary && !background);
	cac_calls++;
	if (cac_fail)
		return -1;
	iface->cac_started = 1;
	return 0;
}

static int switch_count, complete_count;

int hostapd_setup_interface_complete(struct hostapd_iface *iface, int err)
{
	assert(!err);
	complete_count++;
	return 0;
}

int hostapd_switch_channel(struct hostapd_data *hapd, struct csa_settings *s)
{
	struct hostapd_freq_params *p = &s->freq_params;

	if (p->bandwidth == 80) {
		assert(p->channel == conf.dfs_fallback);
		assert(p->center_freq1 == p->freq + 30);
	} else {
		assert(p->bandwidth == 160 && p->channel == conf.dfs_target);
		assert(p->center_freq1 == 5000 + 5 * conf.dfs_center);
	}
	assert(s->block_tx && s->cs_count == 5);
	switch_count++;
	return 0;
}

u16 hostapd_get_punct_bitmap(struct hostapd_data *hapd)
{
	return 0;
}

static void reset(void)
{
	int i;
	conf = (struct hostapd_config) {
		.num_bss = 1, .bss = bss_confs, .country = "US",
		.ieee80211h = 1, .ieee80211n = 1, .ieee80211ac = 1,
		.ieee80211ax = 1, .ieee80211be = 1, .channel = 36,
		.hw_mode = HOSTAPD_MODE_IEEE80211A, .secondary_channel = 1,
		.dfs_restore = true, .dfs_target = 36, .dfs_center = 50,
		.dfs_secondary = 1, .op_class = 129,
	};
	hostapd_set_oper_chwidth(&conf, CONF_OPER_CHWIDTH_160MHZ);
	hostapd_set_oper_centr_freq_seg0_idx(&conf, 50);
	ap = (struct hostapd_data) {
		.iface = &phy, .conf = &bss_conf, .iconf = &conf,
		.driver = &driver, .drv_priv = &phy,
	};
	phy = (struct hostapd_iface) {
		.conf = &conf, .bss = aps, .num_bss = 1,
		.state = HAPD_IFACE_ENABLED, .freq = 5180,
		.current_mode = &mode, .drv_flags = WPA_DRIVER_FLAGS_RADAR,
		.dfs_domain = HOSTAPD_DFS_REGION_FCC,
	};
	domain = phy.dfs_domain;
	mode = (struct hostapd_hw_modes) {
		.mode = HOSTAPD_MODE_IEEE80211A, .num_channels = ARRAY_SIZE(channels),
		.channels = channels,
	};
	for (i = 0; i < 20; i++) {
		int chan = (i < 8 ? 36 : (i < 16 ? 100 : 149)) + (i % 8) * 4;
		channels[i] = (struct hostapd_channel_data) {
			.chan = chan, .freq = 5000 + chan * 5,
			.allowed_bw = HOSTAPD_CHAN_WIDTH_20 | HOSTAPD_CHAN_WIDTH_40P |
				HOSTAPD_CHAN_WIDTH_80 | HOSTAPD_CHAN_WIDTH_160,
			.flag = (i < 4 || i >= 16) ? 0 : HOSTAPD_CHAN_RADAR | HOSTAPD_CHAN_DFS_USABLE,
			.dfs_cac_ms = (i < 4 || i >= 16) ? 0 : 60000,
		};
	}
	current = (struct wpa_channel_info) {
		.frequency = 5180, .chanwidth = CHAN_WIDTH_80, .center_frq1 = 5210,
	};
	mode.he_capab[IEEE80211_MODE_AP].he_supported = 1;
	mode.eht_capab[IEEE80211_MODE_AP].eht_supported = 1;
	mode.he_capab[IEEE80211_MODE_AP].phy_cap[HE_PHYCAP_CHANNEL_WIDTH_SET_IDX] =
		HE_PHYCAP_CHANNEL_WIDTH_SET_40MHZ_80MHZ_IN_5G |
		HE_PHYCAP_CHANNEL_WIDTH_SET_160MHZ_IN_5G;
	snapshot = mode;
	snapshot.channels = kernel;
	memcpy(kernel, channels, sizeof(kernel));
	scheduled = NULL;
	stops = starts = checks = no_snapshot = csa = missing_info = 0;
	cac_calls = cac_fail = switch_count = complete_count = 0;
}

static void dispatch(void)
{
	eloop_timeout_handler cb = scheduled;

	assert(cb);
	scheduled = NULL;
	cb(&phy, NULL);
	assert(!scheduled);
}

static void nop(int i)
{
	int f = channels[i].freq;

	assert(!hostapd_dfs_nop_finished(&phy, f, 0, 0, CHAN_WIDTH_20, f, 0));
}

static void fallback(void)
{
	channels[5].flag = HOSTAPD_CHAN_RADAR | HOSTAPD_CHAN_DFS_UNAVAILABLE;
	assert(hostapd_handle_dfs(&phy) == 1);
	assert(conf.channel == 36 && conf.dfs_fallback == 36);
	assert(hostapd_get_oper_chwidth(&conf) == CONF_OPER_CHWIDTH_80MHZ);
	assert(hostapd_get_oper_centr_freq_seg0_idx(&conf) == 42);
	assert(conf.op_class == 128 && !cac_calls && !scheduled);
	phy.state = HAPD_IFACE_ENABLED;
}

int main(void)
{
	int i;
	struct hostapd_freq_params target = {
		.freq = 5180, .bandwidth = 160, .center_freq1 = 5250,
		.sec_channel_offset = 1,
	};

	reset();
	assert(!hostapd_dfs_reject_switch(&phy, &target));
	for (i = 0; i < 8; i++) {
		reset();
		fallback();
		kernel[i].flag |= HOSTAPD_CHAN_DISABLED;
		nop(5);
		dispatch();
		assert(!stops && !switch_count);
		kernel[i].flag &= ~HOSTAPD_CHAN_DISABLED;
		kernel[i].allowed_bw &= ~HOSTAPD_CHAN_WIDTH_160;
		assert(hostapd_dfs_reject_switch(&phy, &target));
		kernel[i].allowed_bw |= HOSTAPD_CHAN_WIDTH_160;
		kernel[i].freq++;
		assert(hostapd_dfs_reject_switch(&phy, &target));
	}
	for (i = 4; i < 8; i++) {
		reset();
		fallback();
		kernel[i].flag = HOSTAPD_CHAN_RADAR | HOSTAPD_CHAN_DFS_UNAVAILABLE;
		assert(hostapd_dfs_reject_switch(&phy, &target));
		nop(5);
		dispatch();
		assert(!stops && !switch_count);
		kernel[i].flag = HOSTAPD_CHAN_RADAR;
		assert(hostapd_dfs_reject_switch(&phy, &target));
		kernel[i].flag = 0;
		assert(hostapd_dfs_reject_switch(&phy, &target));
	}

	reset();
	fallback();
	nop(9);
	assert(!scheduled);
	nop(5);
	hostapd_dfs_cancel_restore(&phy);
	assert(!scheduled);
	no_snapshot = 1; nop(5); dispatch();
	no_snapshot = 0; domain = HOSTAPD_DFS_REGION_ETSI; nop(5); dispatch();
	domain = phy.dfs_domain; current.center_frq1 = 5775; nop(5); dispatch();
	current.center_frq1 = 5210; missing_info = 1; nop(5); dispatch();
	missing_info = 0; csa = 1; nop(5); dispatch();
	csa = 0; phy.cac_started = 1; nop(5); dispatch();
	phy.cac_started = 0; nop(5); phy.state = HAPD_IFACE_DISABLED; dispatch();
	phy.state = HAPD_IFACE_ENABLED; nop(5); conf.dfs_target = 0; dispatch();
	assert(!stops && !starts && !switch_count);

	/* Channel ownership and regulatory guards take priority. */
	reset();
	fallback();
	phy.drv_flags |= WPA_DRIVER_FLAGS_DFS_OFFLOAD;
	nop(5);
	assert(!scheduled);
	phy.drv_flags = WPA_DRIVER_FLAGS_RADAR;
	conf.acs = 1; nop(5); dispatch();
	conf.acs = 0; phy.assisted_dfs = true; nop(5); dispatch();
	phy.assisted_dfs = false; phy.num_bss = 2; nop(5); dispatch();
	phy.num_bss = 1; conf.country[0] = 'X'; nop(5); dispatch();
	conf.country[0] = 'U'; phy.freq = 2412; nop(5); dispatch();
	assert(!stops && !switch_count && !checks);

	/* Radar in service uses a single CSA, even with another legal 160.
	 * A NOP event is insufficient while any other subchannel is blocked. */
	reset();
	assert(!hostapd_dfs_radar_detected(&phy, 5180, 1, 1, CHAN_WIDTH_160,
					   5250, 0));
	assert(switch_count == 1 && !stops && !scheduled && conf.dfs_fallback == 36);
	hostapd_set_oper_chwidth(&conf, CONF_OPER_CHWIDTH_80MHZ);
	hostapd_set_oper_centr_freq_seg0_idx(&conf, 42);
	memcpy(kernel, channels, sizeof(kernel));
	for (i = 4; i < 8; i++) {
		kernel[i].flag = HOSTAPD_CHAN_RADAR | HOSTAPD_CHAN_DFS_USABLE;
		nop(i);
		nop(i);
		dispatch();
		assert(stops == (i == 7));
	}
	assert(starts == 1 && !conf.dfs_fallback);
	assert(hostapd_handle_dfs(&phy) == 0 && phy.cac_started && cac_calls == 1);
	assert(phy.state == HAPD_IFACE_DFS);
	assert(!hostapd_dfs_radar_detected(&phy, 5180, 0, 0, CHAN_WIDTH_160,
					   5250, 0));
	assert(complete_count == 1 && !phy.cac_started && conf.dfs_fallback == 36);
	assert(!scheduled && starts == 1);

	/* A different fixed primary and center must be restored from config. */
	reset();
	conf.ieee80211be = 0;
	conf.channel = conf.dfs_target = 100;
	conf.dfs_center = 114;
	hostapd_set_oper_centr_freq_seg0_idx(&conf, 114);
	phy.freq = 5500;
	channels[10].flag = HOSTAPD_CHAN_RADAR | HOSTAPD_CHAN_DFS_UNAVAILABLE;
	assert(hostapd_handle_dfs(&phy) == 1 && conf.dfs_fallback == 36);
	nop(10);
	dispatch();
	assert(conf.channel == 100 && conf.he_oper_centr_freq_seg0_idx == 114);
	assert(hostapd_handle_dfs(&phy) == 0 && phy.cac_started && cac_calls == 1);
	assert(!hostapd_dfs_complete_cac(&phy, 1, 5500, 1, 1, CHAN_WIDTH_160, 5570, 0));
	assert(complete_count == 1 && !phy.cac_started);

	reset();
	fallback();
	for (i = 4; i < 8; i++)
		kernel[i].flag = HOSTAPD_CHAN_RADAR | HOSTAPD_CHAN_DFS_AVAILABLE;
	nop(4);
	dispatch();
	assert(switch_count == 1 && !stops && !cac_calls);
	nop(5);
	assert(!scheduled);
	reset();
	conf.dfs_target = 0;
	hostapd_set_oper_chwidth(&conf, CONF_OPER_CHWIDTH_80MHZ);
	hostapd_set_oper_centr_freq_seg0_idx(&conf, 42);
	nop(5);
	assert(!scheduled && !checks && !stops && !switch_count);
	/* CAC rejection only permits an eligible non-radar block. */
	reset();
	cac_fail = 1;
	assert(hostapd_handle_dfs(&phy) == 1 && !phy.cac_started);
	assert(conf.dfs_fallback == 36 && conf.op_class == 128 && !scheduled);
	reset();
	cac_fail = 1;
	channels[0].allowed_bw &= ~HOSTAPD_CHAN_WIDTH_80;
	assert(hostapd_handle_dfs(&phy) == 1);
	assert(conf.dfs_fallback == 149 && conf.channel == 149);
	assert(conf.eht_oper_centr_freq_seg0_idx == 155);
	reset();
	cac_fail = 1;
	channels[0].allowed_bw &= ~HOSTAPD_CHAN_WIDTH_80;
	channels[16].flag = HOSTAPD_CHAN_NO_IR;
	assert(hostapd_handle_dfs(&phy) < 0 && !conf.dfs_fallback);
	assert(hostapd_get_oper_chwidth(&conf) == CONF_OPER_CHWIDTH_160MHZ);
	reset();
	target.freq = 5745;
	target.center_freq1 = 5815;
	assert(hostapd_dfs_reject_switch(&phy, &target));
	puts("PASS: DFS fallback, NOP eligibility, CSA, CAC and fixed channel return");
	return 0;
}
