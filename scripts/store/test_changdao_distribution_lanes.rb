# Fastfile control-flow tests. Apple, Xcode and the stage verifier are stubbed.
require "minitest/autorun"

LANES = {}
EVENTS = []
def default_platform(*) end
def platform(*)
  yield
end
def desc(*) end
def lane(name, &block)
  LANES[name] = block
end
def private_lane(name, &block)
  define_singleton_method(name, &block)
end
module UI
  def self.user_error!(message)
    raise message
  end
  def self.important(*)
    EVENTS.push(:diagnostic_warning)
  end
end

def sh(*args)
  if args[1]&.end_with?("ios_artifact_identity.py")
    return "1.1.0\n" if args[2] == "version"

    EVENTS << :artifact_identity
  elsif args[1]&.end_with?("stage_changdao_release.py")
    scope = args.fetch(args.index("--scope") + 1)
    artifact = args.index("--artifact")
    if artifact
      EVENTS << [:verified_ipa, args.fetch(artifact + 1), scope]
    else
      EVENTS << [:verified_stage, scope]
      raise "fixture rejected" if ENV["STUB_REJECT_STAGE"] == "1"
    end
  elsif args == ["mise", "exec", "--", "tuist", "generate", "--no-open"]
    EVENTS << [:generate, ENV["TUIST_CHANGDAO_RELEASE_STAGE"], ENV["TUIST_CHANGDAO_RELEASE_SCOPE"]]
  end
  ""
end
def app_store_connect_api_key(**)
  EVENTS << :apple_auth
  :fake
end
def match(**)
  EVENTS.push(:signing)
end
def setup_ci(**)
  EVENTS.push(:ci_signing)
end
def build_app(**)
  EVENTS << [:build, ENV["TUIST_CHANGDAO_RELEASE_STAGE"]]
  "candidate.ipa"
end
def upload_to_testflight(**options)
  EVENTS.push([:testflight, options.fetch(:ipa)])
end
def upload_to_app_store(**options)
  EVENTS.push([:appstore, options.fetch(:ipa), options.values_at(
    :skip_metadata, :skip_screenshots, :skip_app_version_update, :submit_for_review
  )])
end

load File.expand_path("../../fastlane/Fastfile", __dir__)

class ChangDaoDistributionLaneTests < Minitest::Test
  ENV_KEYS = %w[CI GITHUB_ACTIONS BUILD_NUMBER CHANGDAO_RELEASE_STAGE CHANGDAO_RELEASE_EVIDENCE_DIR
                TUIST_CHANGDAO_LISTENING_QA_STAGE TUIST_CHANGDAO_RELEASE_STAGE TUIST_CHANGDAO_RELEASE_SCOPE
                CHANGDAO_RELEASE_SCOPE CHANGDAO_DIAGNOSTIC_BETA STUB_REJECT_STAGE].freeze

  def setup
    @saved = ENV_KEYS.to_h { |key| [key, ENV.delete(key)] }
    ENV["BUILD_NUMBER"] = "7"
    EVENTS.clear
    use_scheme("DaodejingReader")
  end

  def teardown
    @saved.each { |key, value| ENV[key] = value }
  end

  def use_scheme(scheme)
    Object.send(:remove_const, :APP_SCHEME)
    Object.const_set(:APP_SCHEME, scheme)
  end

  def verified_inputs
    ENV["CHANGDAO_RELEASE_STAGE"] = "verified-test-stage"
    ENV["CHANGDAO_RELEASE_EVIDENCE_DIR"] = "receipt-fixture"
  end

  def test_beta_and_release_stop_before_apple_without_stage
    [:beta, :release].each do |lane|
      assert_match(/CHANGDAO_RELEASE_STAGE/, assert_raises(RuntimeError) { LANES.fetch(lane).call }.message)
      assert_empty EVENTS
    end
  end

  def test_both_lanes_verify_before_signing_and_upload_the_same_checked_ipa
    verified_inputs
    { beta: :testflight, release: :appstore }.each do |lane, endpoint|
      LANES.fetch(lane).call
      upload = [endpoint, "candidate.ipa"]
      upload << [true, true, true, false] if lane == :release
      assert_equal [[:verified_stage, "french-first"], :apple_auth, :signing,
                    [:generate, "verified-test-stage", "french-first"], [:build, nil], :artifact_identity,
                    [:verified_ipa, "candidate.ipa", "french-first"], upload], EVENTS
      assert_nil ENV["TUIST_CHANGDAO_RELEASE_STAGE"]
      assert_nil ENV["TUIST_CHANGDAO_RELEASE_SCOPE"]
      EVENTS.clear
    end
  end

  def test_rejected_stage_is_not_signed_or_uploaded
    verified_inputs
    ENV["STUB_REJECT_STAGE"] = "1"
    assert_match(/fixture rejected/, assert_raises(RuntimeError) { LANES.fetch(:beta).call }.message)
    assert_equal [[:verified_stage, "french-first"]], EVENTS
  end

  def test_private_qa_is_rejected_before_even_verifying_release_stage
    verified_inputs
    ENV["TUIST_CHANGDAO_LISTENING_QA_STAGE"] = "private-stage"
    assert_match(/Private listening QA/, assert_raises(RuntimeError) { LANES.fetch(:beta).call }.message)
    assert_empty EVENTS
  end

  def test_diagnostic_is_explicitly_local_beta_only
    ENV["CHANGDAO_DIAGNOSTIC_BETA"] = "1"
    LANES.fetch(:beta).call
    assert_equal [:diagnostic_warning, :apple_auth, :signing, [:generate, nil, nil], [:build, nil],
                  :artifact_identity, [:testflight, "candidate.ipa"]], EVENTS
    EVENTS.clear
    assert_match(/explicit local/, assert_raises(RuntimeError) { LANES.fetch(:release).call }.message)
    ENV["CI"] = "true"
    assert_match(/explicit local/, assert_raises(RuntimeError) { LANES.fetch(:beta).call }.message)
    assert_empty EVENTS
  end

  def test_diagnostic_must_not_mix_with_real_stage_inputs
    verified_inputs
    ENV["CHANGDAO_DIAGNOSTIC_BETA"] = "1"
    assert_match(/Do not mix/, assert_raises(RuntimeError) { LANES.fetch(:beta).call }.message)
    assert_empty EVENTS
  end

  def test_other_scheme_is_not_required_to_have_changdao_content
    use_scheme("Zhuangzi")
    LANES.fetch(:beta).call
    assert_equal [:apple_auth, :signing, [:generate, nil, nil], [:build, nil], :artifact_identity,
                  [:testflight, "candidate.ipa"]], EVENTS
  end

  def test_other_scheme_keeps_existing_metadata_upload_options
    use_scheme("Zhuangzi")
    LANES.fetch(:release).call
    assert_equal [:appstore, "candidate.ipa", [false, false, false, false]], EVENTS.last
  end
end
