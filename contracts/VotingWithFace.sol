// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

/**
 * @title VotingWithFace
 * @dev A gas-efficient smart contract for blockchain-based voting with facial verification
 * @notice Stores candidates, votes, and face embeddings for each voter
 */
contract VotingWithFace {
    // ============ STRUCTS ============
    
    /**
     * @dev Candidate structure to store candidate information
     * @param name Candidate's name
     * @param voteCount Total number of votes received
     */
    struct Candidate {
        string name;
        uint256 voteCount;
    }
    
    /**
     * @dev Voter structure to store voter information
     * @param userId Unique user identifier (from database)
     * @param voterIdString Voter ID string from database (stored as bytes32 for gas efficiency)
     * @param name Voter name
     * @param candidateId ID of the candidate voted for
     * @param faceEmbedding Facial recognition embedding stored as bytes
     * @param hasVoted Flag to prevent double voting (packed with other fields for gas efficiency)
     */
    struct Voter {
        uint256 userId;
        bytes32 voterIdString;  // Voter ID from database (converted to bytes32)
        string name;            // Voter name
        uint256 candidateId;
        bytes faceEmbedding;
        bool hasVoted;
    }
    
    // ============ STATE VARIABLES ============
    
    /// @dev Mapping from candidate ID to Candidate struct
    mapping(uint256 => Candidate) public candidates;
    
    /// @dev Mapping from voter address to Voter struct
    mapping(address => Voter) public voters;
    
    /// @dev Mapping from voter ID (bytes32) to voter address (for lookup by voter_id)
    mapping(bytes32 => address) public voterIdToAddress;
    
    /// @dev Array to store all candidate IDs for enumeration
    uint256[] public candidateIds;
    
    /// @dev Total number of candidates
    uint256 public candidateCount;
    
    /// @dev Total number of votes cast
    uint256 public totalVotes;
    
    /// @dev Contract owner/administrator
    address public owner;
    
    // ============ EVENTS ============
    
    /**
     * @dev Emitted when a vote is cast
     * @param voter Address of the voter
     * @param candidateId ID of the candidate voted for
     * @param userId User ID of the voter
     */
    event Voted(address indexed voter, uint256 indexed candidateId, uint256 userId);
    
    /**
     * @dev Emitted when candidates are initialized
     * @param candidateCount Number of candidates initialized
     */
    event CandidatesInitialized(uint256 candidateCount);
    
    /**
     * @dev Emitted when a voter is registered
     * @param voter Address of the registered voter
     * @param userId User ID of the voter
     */
    event VoterRegistered(address indexed voter, uint256 userId);
    
    // ============ MODIFIERS ============
    
    /// @dev Ensures only the owner can call the function
    modifier onlyOwner() {
        require(msg.sender == owner, "VotingWithFace: Only owner can call this function");
        _;
    }
    
    /// @dev Ensures the candidate ID is valid
    modifier validCandidate(uint256 _candidateId) {
        require(_candidateId < candidateCount && _candidateId < candidateIds.length, "VotingWithFace: Invalid candidate ID");
        require(candidates[_candidateId].voteCount > 0 || bytes(candidates[_candidateId].name).length > 0, "VotingWithFace: Candidate does not exist");
        _;
    }
    
    // ============ CONSTRUCTOR ============
    
    /**
     * @dev Initializes the contract with candidate names
     * @param _candidateNames Array of candidate names to initialize
     */
    constructor(string[] memory _candidateNames) {
        require(_candidateNames.length > 0, "VotingWithFace: At least one candidate required");
        require(_candidateNames.length <= 100, "VotingWithFace: Too many candidates");
        
        owner = msg.sender;
        candidateCount = _candidateNames.length;
        
        // Initialize candidates
        for (uint256 i = 0; i < _candidateNames.length; i++) {
            require(bytes(_candidateNames[i]).length > 0, "VotingWithFace: Candidate name cannot be empty");
            candidates[i] = Candidate({
                name: _candidateNames[i],
                voteCount: 0
            });
            candidateIds.push(i);
        }
        
        emit CandidatesInitialized(candidateCount);
    }
    
    // ============ PUBLIC FUNCTIONS ============
    
    /**
     * @dev Allows a voter to cast a vote
     * @param _userId Unique user identifier
     * @param _candidateId ID of the candidate to vote for
     * @param _faceEmbedding Facial recognition embedding as bytes
     * @notice Each address can only vote once. Face embedding must be provided.
     */
    function vote(
        uint256 _userId,
        uint256 _candidateId,
        bytes calldata _faceEmbedding
    ) external validCandidate(_candidateId) {
        require(!voters[msg.sender].hasVoted, "VotingWithFace: You have already voted");
        require(_faceEmbedding.length > 0, "VotingWithFace: Face embedding is required");
        require(_userId > 0, "VotingWithFace: Invalid user ID");
        
        // Load voter from storage
        Voter storage voter = voters[msg.sender];
        
        // Determine the correct User ID
        // If voter was pre-registered, their userId is already set. We must use that.
        // If it's a new voter, we use the provided _userId.
        uint256 finalUserId = voter.userId;
        
        if (finalUserId == 0) {
            // New voter: Set the userId
            voter.userId = _userId;
            finalUserId = _userId;
        }
        
        // Update candidate vote count
        candidates[_candidateId].voteCount++;
        
        // Update vote-specific fields
        voter.candidateId = _candidateId;
        voter.faceEmbedding = _faceEmbedding;
        voter.hasVoted = true;
        
        // Increment total votes
        totalVotes++;
        
        // Emit event with the ACTUAL userId used in storage
        emit Voted(msg.sender, _candidateId, finalUserId);
    }
    
    /**
     * @dev Retrieves voter information by address
     * @param _voter Address of the voter
     * @return userId User ID of the voter
     * @return voterIdString Voter ID string from database
     * @return name Voter name
     * @return candidateId ID of the candidate voted for
     * @return faceEmbedding Facial recognition embedding
     * @return hasVoted Whether the voter has voted
     */
    function getVoter(address _voter) 
        external 
        view 
        returns (
            uint256 userId,
            bytes32 voterIdString,
            string memory name,
            uint256 candidateId,
            bytes memory faceEmbedding,
            bool hasVoted
        ) 
    {
        Voter memory voter = voters[_voter];
        return (
            voter.userId,
            voter.voterIdString,
            voter.name,
            voter.candidateId,
            voter.faceEmbedding,
            voter.hasVoted
        );
    }
    
    /**
     * @dev Get voter address by voter ID
     * @param _voterId Voter ID as bytes32
     * @return voterAddress Address of the voter
     */
    function getVoterAddressByVoterId(bytes32 _voterId) external view returns (address) {
        return voterIdToAddress[_voterId];
    }
    
    /**
     * @dev Retrieves candidate information by candidate ID
     * @param _candidateId ID of the candidate
     * @return name Name of the candidate
     * @return voteCount Total number of votes received
     */
    function getCandidate(uint256 _candidateId) 
        external 
        view 
        validCandidate(_candidateId)
        returns (
            string memory name,
            uint256 voteCount
        ) 
    {
        Candidate memory candidate = candidates[_candidateId];
        return (candidate.name, candidate.voteCount);
    }
    
    /**
     * @dev Get all candidate IDs
     * @return Array of all candidate IDs
     */
    function getAllCandidateIds() external view returns (uint256[] memory) {
        return candidateIds;
    }
    
    /**
     * @dev Get vote count for a specific candidate
     * @param _candidateId ID of the candidate
     * @return voteCount Number of votes for the candidate
     */
    function getCandidateVoteCount(uint256 _candidateId) 
        external 
        view 
        validCandidate(_candidateId)
        returns (uint256) 
    {
        return candidates[_candidateId].voteCount;
    }
    
    /**
     * @dev Check if an address has voted
     * @param _voter Address to check
     * @return hasVotedStatus Whether the address has voted
     */
    function hasVoted(address _voter) external view returns (bool hasVotedStatus) {
        return voters[_voter].hasVoted;
    }
    
    /**
     * @dev Get total number of candidates
     * @return count Number of candidates
     */
    function getCandidateCount() external view returns (uint256) {
        return candidateCount;
    }
    
    /**
     * @dev Get total number of votes cast
     * @return count Total votes
     */
    function getTotalVotes() external view returns (uint256) {
        return totalVotes;
    }
    
    // ============ OWNER FUNCTIONS ============
    
    /**
     * @dev Register a voter with their data (owner only)
     * @param _voterAddress Address of the voter
     * @param _userId User ID from database (converted to uint256)
     * @param _voterIdString Voter ID string from database (converted to bytes32)
     * @param _name Voter name
     * @param _faceEmbedding Face embedding as bytes
     * @notice This pre-registers voters without marking them as voted
     */
    function registerVoter(
        address _voterAddress,
        uint256 _userId,
        bytes32 _voterIdString,
        string memory _name,
        bytes calldata _faceEmbedding
    ) external onlyOwner {
        require(_voterAddress != address(0), "VotingWithFace: Invalid address");
        require(_userId > 0, "VotingWithFace: Invalid user ID");
        require(bytes(_name).length > 0, "VotingWithFace: Name required");
        require(_faceEmbedding.length > 0, "VotingWithFace: Face embedding required");
        require(voterIdToAddress[_voterIdString] == address(0), "VotingWithFace: Voter ID already registered");
        
        // Register voter (hasVoted = false, candidateId = 0 as placeholder)
        voters[_voterAddress] = Voter({
            userId: _userId,
            voterIdString: _voterIdString,
            name: _name,
            candidateId: 0,
            faceEmbedding: _faceEmbedding,
            hasVoted: false
        });
        
        // Map voter ID to address
        voterIdToAddress[_voterIdString] = _voterAddress;
        
        emit VoterRegistered(_voterAddress, _userId);
    }
    
    /**
     * @dev Register multiple voters at once (owner only)
     * @param _voterAddresses Array of voter addresses
     * @param _userIds Array of user IDs
     * @param _voterIdStrings Array of voter ID strings (as bytes32)
     * @param _names Array of voter names
     * @param _faceEmbeddings Array of face embeddings
     * @notice Batch registration for efficiency
     */
    function registerVotersBatch(
        address[] calldata _voterAddresses,
        uint256[] calldata _userIds,
        bytes32[] calldata _voterIdStrings,
        string[] memory _names,
        bytes[] calldata _faceEmbeddings
    ) external onlyOwner {
        require(
            _voterAddresses.length == _userIds.length && 
            _userIds.length == _voterIdStrings.length &&
            _voterIdStrings.length == _names.length &&
            _names.length == _faceEmbeddings.length,
            "VotingWithFace: Array length mismatch"
        );
        
        for (uint256 i = 0; i < _voterAddresses.length; i++) {
            require(_voterAddresses[i] != address(0), "VotingWithFace: Invalid address");
            require(_userIds[i] > 0, "VotingWithFace: Invalid user ID");
            require(bytes(_names[i]).length > 0, "VotingWithFace: Name required");
            require(_faceEmbeddings[i].length > 0, "VotingWithFace: Face embedding required");
            require(voterIdToAddress[_voterIdStrings[i]] == address(0), "VotingWithFace: Voter ID already registered");
            
            voters[_voterAddresses[i]] = Voter({
                userId: _userIds[i],
                voterIdString: _voterIdStrings[i],
                name: _names[i],
                candidateId: 0,
                faceEmbedding: _faceEmbeddings[i],
                hasVoted: false
            });
            
            // Map voter ID to address
            voterIdToAddress[_voterIdStrings[i]] = _voterAddresses[i];
            
            emit VoterRegistered(_voterAddresses[i], _userIds[i]);
        }
    }
    
    /**
     * @dev Add a new candidate dynamically (owner only)
     * @param _name Name of the candidate
     * @notice Can only be called by the contract owner
     */
    function addCandidate(string memory _name) external onlyOwner {
        require(bytes(_name).length > 0, "VotingWithFace: Candidate name cannot be empty");
        require(candidateCount < 100, "VotingWithFace: Maximum candidate limit reached");
        
        // Use current candidateCount as the new candidate ID
        uint256 newCandidateId = candidateCount;
        
        // Initialize new candidate
        candidates[newCandidateId] = Candidate({
            name: _name,
            voteCount: 0
        });
        
        candidateIds.push(newCandidateId);
        candidateCount++;
        
        emit CandidatesInitialized(candidateCount);
    }
    
    /**
     * @dev Add multiple candidates at once (owner only)
     * @param _names Array of candidate names
     * @notice Can only be called by the contract owner
     */
    function addCandidates(string[] memory _names) external onlyOwner {
        require(_names.length > 0, "VotingWithFace: At least one candidate required");
        require(candidateCount + _names.length <= 100, "VotingWithFace: Too many candidates");
        
        for (uint256 i = 0; i < _names.length; i++) {
            require(bytes(_names[i]).length > 0, "VotingWithFace: Candidate name cannot be empty");
            
            uint256 newCandidateId = candidateCount;
            candidates[newCandidateId] = Candidate({
                name: _names[i],
                voteCount: 0
            });
            candidateIds.push(newCandidateId);
            candidateCount++;
        }
        
        emit CandidatesInitialized(candidateCount);
    }
}

